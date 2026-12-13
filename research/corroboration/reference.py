"""Text only. Local, deterministic Qwen run. Save no labels."""

import argparse
import json
from pathlib import Path
import time
from fast_memory import local_reference as local
from passage_memory.reference import manifest
from capability_lab.experiment import signature, check, dump
from .pairs import pairs

DIGEST = "dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364"
OPTIONS = dict(local.OPTIONS, num_predict=8, num_thread=5)


def prompt(r):
    return (
        "Does the premise entail the hypothesis? Answer YES if a reader can reasonably infer the hypothesis from the premise, otherwise answer NO. "
        "Answer with one word only, YES or NO.\n\nPremise: "
        + r.text
        + "\nHypothesis: "
        + r.hypothesis
        + "\nAnswer:"
    )


def validate(blob, r):
    check(
        blob["key"] == r.key
        and blob["digest"] == DIGEST
        and blob["settings"] == OPTIONS
        and blob["prompt"] == signature(prompt(r)),
        "prompt mismatch",
    )
    reply = blob["reply"]
    check(
        reply["done"]
        and reply["model"] == local.MODEL
        and 0 < reply["prompt_eval_count"] < OPTIONS["num_ctx"] - OPTIONS["num_predict"],
        "bad reply",
    )
    return (
        {"YES": 1, "NO": 0}.get(reply["response"].strip().upper(), -1)
        if reply.get("done_reason") == "stop"
        else -1
    )


def run(root, models, out):
    inputs = pairs(root)
    check(DIGEST in manifest(models), "different reference")
    dest = out / "answers"
    dest.mkdir(exist_ok=True)
    t = time.monotonic()
    with local.local(models, out) as (port, meta):
        check(meta["digest"] == DIGEST, "different model")
        settings = dict(digest=DIGEST, options=OPTIONS, server=local.request(port, "/api/version"))
        file = out / "settings.json"
        if not file.exists():
            file.write_bytes(dump(settings))
        check(json.loads(file.read_bytes()) == settings, "different parameters")
        for i, r in enumerate(inputs):
            f = dest / f"{i:04d}.json"
            if not f.exists():
                reply = local.request(
                    port,
                    "/api/generate",
                    dict(
                        model=local.MODEL,
                        prompt=prompt(r),
                        stream=False,
                        options=OPTIONS,
                        keep_alive="2m",
                    ),
                )
                rec = dict(
                    key=r.key,
                    prompt=signature(prompt(r)),
                    digest=DIGEST,
                    settings=OPTIONS,
                    reply={k: v for k, v in reply.items() if k != "context"},
                )
                validate(rec, r)
                temp = f.with_suffix(".part")
                temp.write_bytes(dump(rec))
                temp.rename(f)
            validate(json.loads(f.read_bytes()), r)
            if i == 0 or (i + 1) % 10 == 0:
                print(i + 1, round(time.monotonic() - t, 1), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "models", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
