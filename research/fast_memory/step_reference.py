"""M2 diagnostic. Qwen as a single-transition reader with explicit output feedback."""
import argparse
import json
from pathlib import Path

from .local_reference import MODEL, OPTIONS, local, request
from .paths import ALPHABET, SEEDS, cases, score


def step_prompt(rules, queries):
    return ("Read the transition rules. Each line contains a state letter, an input digit and a result letter. "
            "For a repeated (state,digit) pair, ONLY the last rule counts. "
            "Each query below is independent. Look up the result letter for each query. "
            "Return a JSON array with one result letter per query in the given order.\nRules\n"
            +"\n".join(" ".join(row) for row in rules)+"\nQueries\n"
            +"\n".join(" ".join(q) for q in queries)+"\nResults\n")


def rollout(case, generate):
    states = [s for s, _ in case.queries]
    outputs = [""]*len(states)
    history = []
    for t in range(max(len(ops) for _, ops in case.queries)):
        active = [i for i, (_, ops) in enumerate(case.queries) if t < len(ops)]
        batch = [(states[i], case.queries[i][1][t]) for i in active]
        prompt = step_prompt(case.rules, batch)
        reply = generate(t, prompt, len(batch))
        if reply["model"] != MODEL or not reply["done"]:
            raise RuntimeError("unverified local response")
        try:
            letters = json.loads(reply["response"])
        except json.JSONDecodeError:
            letters = None
        valid = (isinstance(letters, list) and len(letters) == len(active)
                 and all(isinstance(s, str) and len(s) == 1 and s in ALPHABET for s in letters))
        history.append(dict(prompt=prompt, valid=valid, response=reply["response"], active=active,
                            metrics={k: v for k, v in reply.items() if k not in ("response", "context")}))
        if not valid:
            break
        for i, ch in zip(active, letters, strict=True):
            outputs[i] += ch
            states[i] = ch
    return dict(history=history, scores=score(case, outputs))


def run(models, work, reference):
    settings = json.loads((reference/"settings.json").read_text())
    with local(models, work) as (port, meta):
        if (settings["model"] != meta or settings["server"] != request(port, "/api/version")
                or settings["options"] != OPTIONS):
            raise ValueError("model version or options changed")
        for seed in SEEDS:
            for case in cases(seed):
                stem = f"{seed}-{case.condition}"
                baseline = json.loads((reference/(stem+".json")).read_text())
                if baseline["prompt"] != case.prompt() or baseline["model"] != meta["digest"]:
                    raise ValueError("wrong paired stream")

                def generate(t, prompt, n):
                    path = work/f"{stem}-{t}.json"
                    schema = {"type": "array", "items": {"type": "string", "enum": list(ALPHABET)},
                              "minItems": n, "maxItems": n}
                    data = dict(model=MODEL, prompt=prompt, format=schema, stream=False,
                                options=OPTIONS, keep_alive="2m")
                    if path.exists():
                        old = json.loads(path.read_text())
                        if old["request"] != data:
                            raise ValueError("incompatible reference")
                        return old["reply"]
                    reply = request(port, "/api/generate", data)
                    reply.pop("context", None)
                    tmp = path.with_suffix(".part")
                    tmp.write_text(json.dumps(dict(request=data, reply=reply), indent=2))
                    tmp.replace(path)
                    return reply

                result = rollout(case, generate)
                path = work/(stem+".json")
                if path.exists() and json.loads(path.read_text()) != result:
                    raise ValueError("step replay differs")
                if not path.exists():
                    path.write_text(json.dumps(result, indent=2))
                print(stem, len(result["history"]), sum(r["exact"] for r in result["scores"]), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--models", type=Path, default=Path.home()/".ollama/models")
    args = parser.parse_args()
    run(args.models.resolve(), args.work.resolve(), args.reference.resolve())
