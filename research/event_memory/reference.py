"""Fixed single-question comparison on a private CPU-only local instance."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, signature
from corroboration.evaluate import write, read as load
from fast_memory import local_reference as local
from passage_memory.reference import manifest
from response_memory.reference import DIGEST
from .pairs import sample, inputs

OPTIONS = dict(local.OPTIONS, num_ctx=4096, num_predict=128, num_thread=4)
TASK = """Answer the question with exactly one contiguous span copied from the sentence. Copy the full answer, including any associated modifiers and determiners. Use only the words given in the sentence. Output just the answer, without added punctuation, quotes or explanation."""


def prompt(item):
    return (
        TASK
        + "\nSentence: "
        + " ".join(item["tokens"])
        + "\nQuestion: "
        + item["question"]
        + "\nAnswer:"
    )


def verify(q, record):
    r = record["response"]
    check(
        record["key"] == q["key"]
        and record["prompt"] == signature(prompt(q))
        and r["done"]
        and r["model"] == local.MODEL
        and 0 < r["prompt_eval_count"] < OPTIONS["num_ctx"] - OPTIONS["num_predict"],
        "bad response",
    )
    return r["response"].strip() if r.get("done_reason") == "stop" else ""


def open_sample(data):
    seen = set()
    result = []
    for q in sorted(inputs(data, "test"), key=lambda x: signature([20009, x["key"]])):
        if q["group"] not in seen:
            result.append(q)
            seen.add(q["group"])
        if len(result) == 96:
            break
    check(len(result) == 96, "too few free questions")
    return result


def run(data, models, out, free=False):
    items = open_sample(data) if free else [x for x, p, y in sample(data)]
    check(DIGEST in manifest(models), "model mismatch")
    with local.local(models, out) as (port, meta):
        check(meta["digest"] == DIGEST, "model changed")
        setting = dict(
            options=OPTIONS,
            digest=DIGEST,
            version=local.request(port, "/api/version"),
            items=signature(items),
        )
        file = out / "settings.json"
        if not file.exists():
            write(file, setting)
        check(load(file) == setting, "settings changed")
        answers = []
        for i, x in enumerate(items):
            path = out / f"{i:04d}.json"
            if not path.exists():
                reply = local.request(
                    port,
                    "/api/generate",
                    dict(model=local.MODEL, prompt=prompt(x), stream=False, options=OPTIONS),
                )
                write(
                    path,
                    dict(
                        key=x["key"],
                        prompt=signature(prompt(x)),
                        response={k: v for k, v in reply.items() if k != "context"},
                    ),
                )
            ans = verify(x, load(path))
            answers.append(ans)
            print(i + 1, bool(ans), flush=True)
        write(out / "qwen.json", answers)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--free", action="store_true")
    for name in ("data", "models", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
