"""One local, zero-shot external control on known and novel field combinations."""

import argparse
import json
from pathlib import Path
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import write, read as load
from fast_memory import local_reference as local
from passage_memory.reference import manifest
from .corpus import fields, schema

DIGEST = "dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364"
OPTIONS = dict(local.OPTIONS, num_ctx=4096, num_predict=192, num_thread=5)
INSTRUCTION = """You are the assistant in a task-oriented conversation. Write only the next natural English reply to the user. Express each listed dialogue act. Copy every supplied slot value verbatim once, including numbers. Do not invent details. An empty list means the act has no value. Use the service as context. Do not print field names, JSON or commentary."""


def select(training, items):
    known = {schema(q["frame"]) for q in training if q["frame"]["source"] == "sgd"}
    result = []
    used = set()
    for seen in (True, False):
        candidates = [
            q
            for q in items
            if q["frame"]["source"] == "sgd" and (schema(q["frame"]) in known) == seen
        ]
        n = 0
        for q in sorted(candidates, key=lambda x: signature(["g1901", x["key"]])):
            if q["group"] in used:
                continue
            used.add(q["group"])
            result.append(dict(key=q["key"], known=seen, frame=q["frame"]))
            n += 1
            if n == 48:
                break
        check(n == 48, "not enough independent dialogues")
    return result


def prompt(item):
    return INSTRUCTION + "\n" + json.dumps(fields(item), ensure_ascii=False) + "\nReply:"


def verify(inputs, records):
    outputs = {}
    for q, r in zip(inputs, records, strict=True):
        reply = r["reply"]
        check(
            q["key"] == r["key"]
            and r["prompt"] == signature(prompt(q["frame"]))
            and r["model"] == DIGEST
            and reply["done"]
            and reply["model"] == local.MODEL
            and 0 < reply["prompt_eval_count"] < OPTIONS["num_ctx"] - OPTIONS["num_predict"],
            "bad response",
        )
        outputs[q["key"]] = reply["response"].strip() if reply.get("done_reason") == "stop" else ""
    return outputs


def run(data, models, out):
    inputs = select(read(data / "train.json.gz"), read(data / "test.json.gz"))
    check(DIGEST in manifest(models), "unexpected model file")
    with local.local(models, out) as (port, meta):
        check(meta["digest"] == DIGEST, "different weights")
        settings = dict(
            digest=DIGEST,
            input=signature(inputs),
            options=OPTIONS,
            server=local.request(port, "/api/version"),
        )
        p = out / "settings.json"
        if not p.exists():
            write(p, settings)
        check(load(p) == settings, "changed reference settings")
        records = []
        for i, q in enumerate(inputs):
            path = out / f"{i:04d}.json"
            if not path.exists():
                text = prompt(q["frame"])
                reply = local.request(
                    port,
                    "/api/generate",
                    dict(model=local.MODEL, prompt=text, stream=False, options=OPTIONS),
                )
                write(
                    path,
                    dict(
                        key=q["key"],
                        prompt=signature(text),
                        model=DIGEST,
                        reply={k: v for k, v in reply.items() if k != "context"},
                    ),
                )
            records.append(load(path))
            verify([q], records[-1:])
            print(i + 1, records[-1]["reply"].get("done_reason"), flush=True)
    write(out / "qwen.json", verify(inputs, records))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "models", "out"):
        p.add_argument(key, type=Path)
    run(**vars(p.parse_args()))
