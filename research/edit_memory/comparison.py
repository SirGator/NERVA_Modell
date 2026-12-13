"""One local model, one frozen German instruction, identical candidate questions."""

import argparse
import json
from pathlib import Path
from passage_memory import corpus as c, reference
from document_memory import corpus as files
from fast_memory import local_reference as local
from . import care


OPTIONS = dict(temperature=0, seed=71, num_ctx=1024, num_predict=24, num_gpu=0, num_thread=4)
SCHEMA = dict(
    type="object",
    properties={"gleich": {"type": "boolean"}},
    required=["gleich"],
    additionalProperties=False,
)
INSTRUCTION = """Entscheide, ob die gespeicherte Frage und die neue Frage nach derselben Information zu demselben Gegenstand fragen. Die alte Antwort darf nur dann direkt übernommen werden. Nur dasselbe Thema oder dieselbe Person genügt nicht. Bei einer weiterführenden Frage ist die Antwort false. Bei einer Umformulierung mit gleicher Bedeutung ist sie true. Beantworte die Fragen selbst nicht. Gib nur ein JSON-Objekt mit dem booleschen Feld "gleich" aus.
"""


def prepare(folder, blind, gate, threshold, out, *, skip=0, groups=64):
    inputs = files.read(folder / "test-inputs.json")
    labels = files.read(folder / "test-labels.json")
    keys = files.read(folder / "keys.json")
    bank = files.read(blind / "large.json")["events"]
    responses = files.read(blind / "large-answers.json")
    lessons = inputs["lessons"]
    addresses = lessons + files.read(folder / "extra.json")
    cases = {}
    for i, (idx, role) in enumerate(labels):
        cases.setdefault(idx, {})[role] = i

    def order(j):
        return c.digest("9501-" + keys[lessons[j][0]])

    seen = set()
    cutoff = care.threshold(gate, threshold)
    entries = []
    for j in sorted(cases, key=order):
        if "changed" not in cases[j]:
            continue
        loc = inputs["queries"][cases[j]["unrelated"]]
        if loc in seen:
            continue
        seen.add(loc)
        if len(seen) <= skip:
            continue
        for role in ("changed", "related", "unrelated"):
            i = cases[j][role]
            q = keys[inputs["queries"][i]]
            item = bank[i]
            k = item["hybrid"]
            pair = dict(gespeichert=keys[addresses[k][0]], neu=q)
            text = INSTRUCTION + json.dumps(pair, ensure_ascii=False)
            choices = responses[i]["choices"]
            decisions = dict(
                learned=choices["learned"] is not None,
                care=responses[i]["potential"] >= cutoff,
                always=True,
            )
            entries.append(
                (
                    c.digest("9502-" + text),
                    text,
                    dict(j=j, role=role, hit=k == j, decisions=decisions),
                )
            )
        if len(seen) == skip + groups:
            break
    c.check(len(entries) == len({a for a, _, _ in entries}) == groups * 3, "wrong sample")
    entries.sort()
    files.write(out / "prompts.json", [q for _, q, _ in entries])
    files.write(out / "key.json", [row for _, _, row in entries])


def run(models, prompts, out):
    prompts = files.read(prompts)
    allowed = reference.manifest(models)
    with local.local(models, out) as (port, meta):
        c.check(meta["digest"] in allowed, "unverified model")
        spec = dict(
            model=meta, server=local.request(port, "/api/version"), options=OPTIONS, schema=SCHEMA
        )
        settings = out / "settings.json"
        if settings.exists():
            c.check(files.read(settings) == spec, "changed model")
        else:
            files.write(settings, spec)
        for i, prompt in enumerate(prompts):
            path = out / f"{i:03d}.json"
            if path.exists():
                item = files.read(path)
            else:
                reply = local.request(
                    port,
                    "/api/generate",
                    dict(
                        model=local.MODEL,
                        prompt=prompt,
                        format=SCHEMA,
                        options=OPTIONS,
                        stream=False,
                        keep_alive="2m",
                    ),
                )
                item = dict(
                    model=meta["digest"],
                    prompt=c.digest(prompt),
                    reply={k: v for k, v in reply.items() if k != "context"},
                )
                files.write(path, item)
            c.check(
                item["model"] == meta["digest"] and item["prompt"] == c.digest(prompt),
                "different inputs",
            )
            reply = item["reply"]
            c.check(
                reply["done"]
                and reply["model"] == local.MODEL
                and reply["prompt_eval_count"] < OPTIONS["num_ctx"] - OPTIONS["num_predict"],
                "bad generation",
            )
            if i % 16 == 0 or i + 1 == len(prompts):
                print(i + 1, reply["done_reason"], reply["eval_count"], flush=True)


def evaluate(prompts, gold, readings, out, *, groups=64, detailed=False):
    import numpy as np

    keys = files.read(gold)
    settings = files.read(readings / "settings.json")
    c.check(settings["options"] == OPTIONS and settings["schema"] == SCHEMA, "bad reference")
    names = ("qwen", "learned", "care", "always")
    values = {k: {} for k in names}
    bad = 0
    for i, (prompt, row) in enumerate(zip(files.read(prompts), keys, strict=True)):
        saved = files.read(readings / f"{i:03d}.json")
        c.check(
            saved["prompt"] == c.digest(prompt) and saved["model"] == settings["model"]["digest"],
            "wrong prompt",
        )
        reply = saved["reply"]
        try:
            choice = json.loads(reply["response"])
        except ValueError:
            choice = {}
        valid = (
            reply["done_reason"] == "stop"
            and isinstance(choice, dict)
            and set(choice) == {"gleich"}
            and type(choice["gleich"]) is bool
        )
        if not valid:
            bad += 1
        for k, adopt in dict(qwen=choice["gleich"] if valid else None, **row["decisions"]).items():
            correct = (adopt is True and row["hit"]) if row["role"] == "changed" else adopt is False
            values[k].setdefault(row["j"], {})[row["role"]] = int(correct)
    methods = {}
    draws = np.random.default_rng(9503).integers(groups, size=(2000, groups))
    for k in names:
        data = np.asarray(
            [[v[r] for r in ("changed", "unrelated", "related")] for v in values[k].values()]
        )
        c.check(data.shape == (groups, 3) and len(keys) == groups * 3, "wrong groups")
        scores = data @ [0.5, 0.25, 0.25]
        if k == "qwen":
            base = scores
            first = data
        delta = scores - base
        methods[k] = dict(
            totals=data.sum(axis=0).tolist(),
            utility=float(scores.mean()),
            vs_qwen=float(delta.mean()),
            interval=np.quantile(delta[draws].mean(axis=1), [0.025, 0.975]).tolist(),
        )
        if detailed:
            diff = (data - first).mean(axis=1)
            methods[k].update(
                correct=int(data.sum()),
                micro=float(data.mean()),
                micro_delta=float(diff.mean()),
                micro_interval=np.quantile(diff[draws].mean(axis=1), [0.025, 0.975]).tolist(),
            )
    files.write(out, dict(n=len(keys), invalid=bad, results=methods))
    print("summary", bad, methods, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for fn, fields in (
        (prepare, "folder blind gate threshold out"),
        (run, "models prompts out"),
        (evaluate, "prompts gold readings out"),
    ):
        s = subs.add_parser(fn.__name__)
        for field in fields.split():
            s.add_argument(field, type=Path)
        if fn != run:
            s.add_argument("--groups", type=int, default=64)
        if fn == prepare:
            s.add_argument("--skip", type=int, default=0)
        if fn == evaluate:
            s.add_argument("--detailed", action="store_true")
    opt = vars(p.parse_args())
    {f.__name__: f for f in (prepare, run, evaluate)}[opt.pop("action")](**opt)
