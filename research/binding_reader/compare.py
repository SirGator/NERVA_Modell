"""One fixed two-per-article sample. Only questions, passages and model inputs."""

import argparse
from collections import defaultdict
from pathlib import Path
import time

from fast_memory import local_reference as local
from passage_memory import corpus, reference
from visual_reader.compare import DIGEST, OPTIONS
from .data import check, read, write, examples


def selection(source):
    groups = defaultdict(list)
    for r in examples(source, "xquad"):
        groups[r.group].append(r)
    check(len(groups) == 48, "changed articles")
    return [
        x
        for label in sorted(groups)
        for x in sorted(groups[label], key=lambda v: corpus.digest("11317:" + v.key))[:2]
    ]


def verify(record, r):
    reply = record["reply"]
    check(
        record["key"] == r.key
        and record["prompt"] == corpus.digest(reference.prompt(r))
        and record["model"] == DIGEST,
        "changed reference prompt",
    )
    check(
        reply["done"]
        and reply["model"] == local.MODEL
        and 0 < reply["prompt_eval_count"] < OPTIONS["num_ctx"] - OPTIONS["num_predict"],
        "bad response",
    )
    return reply["response"] if reply.get("done_reason") == "stop" else ""


def compare(source, models, out):
    inputs = selection(source)
    check(DIGEST in reference.manifest(models), "different reference")
    start = time.monotonic()
    with local.local(models, out) as (port, meta):
        check(meta["digest"] == DIGEST, "wrong model")
        settings = dict(digest=DIGEST, options=OPTIONS, server=local.request(port, "/api/version"))
        path = out / "settings.json"
        if not path.exists():
            write(path, settings)
        check(read(path) == settings, "different parameters")
        for i, r in enumerate(inputs):
            target = out / f"{i:04d}.json"
            if not target.exists():
                prompt = reference.prompt(r)
                reply = local.request(
                    port,
                    "/api/generate",
                    dict(
                        model=local.MODEL,
                        prompt=prompt,
                        stream=False,
                        options=OPTIONS,
                        keep_alive="2m",
                    ),
                )
                record = dict(
                    key=r.key,
                    prompt=corpus.digest(prompt),
                    model=DIGEST,
                    reply={k: v for k, v in reply.items() if k != "context"},
                )
                verify(record, r)
                write(target, record)
            saved = read(target)
            verify(saved, r)
            print(
                i + 1,
                len(inputs),
                saved["reply"].get("done_reason"),
                round(time.monotonic() - start, 2),
                flush=True,
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "models", "out"):
        p.add_argument(name, type=Path)
    compare(**vars(p.parse_args()))
