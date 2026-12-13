"""Private text-model control on the exact visual transcript. No target labels."""

import argparse
from pathlib import Path
from fast_memory import local_reference as local
from passage_memory import corpus, reference
from .image import read, write, check

DIGEST = "dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364"
OPTIONS = dict(reference.OPTIONS, num_thread=6)


def sample(root, questions, documents):
    rows = reference.sample(corpus.read(root, "test"))
    q = {item["id"]: item for item in read(questions)}
    pages = read(documents)
    result = []
    for r in rows:
        meta = q[r.identity]
        text = pages[meta["page"]]["text"]
        check(meta["question"] == r.prompt.question and text, "question mismatch")
        item = corpus.Example(r.identity, corpus.Input(text, meta["question"]), ())
        result.append((r.identity, reference.prompt(item)))
    check(len(result) == 48, "incomplete comparison")
    return result


def compare(root, questions, documents, models, out):
    inputs = sample(root, questions, documents)
    check(DIGEST in reference.manifest(models), "different reference weights")
    with local.local(models, out) as (port, meta):
        check(meta["digest"] == DIGEST, "wrong reference")
        settings = dict(digest=DIGEST, options=OPTIONS, server=local.request(port, "/api/version"))
        p = out / "settings.json"
        if not p.exists():
            write(p, settings)
        check(read(p) == settings, "changed settings")
        for i, (ident, text) in enumerate(inputs, 1):
            target = out / f"{ident}.json"
            if target.exists():
                row = read(target)
                check(
                    row["prompt"] == corpus.digest(text) and row["model"] == DIGEST,
                    "wrong saved prompt",
                )
                continue
            reply = local.request(
                port,
                "/api/generate",
                dict(
                    model=local.MODEL, prompt=text, stream=False, options=OPTIONS, keep_alive="2m"
                ),
            )
            check(reply["done"] and reply["model"] == local.MODEL, "incomplete answer record")
            check(
                reply["prompt_eval_count"] < OPTIONS["num_ctx"] - OPTIONS["num_predict"],
                "context limit",
            )
            write(
                target,
                dict(
                    prompt=corpus.digest(text),
                    model=DIGEST,
                    reply={k: v for k, v in reply.items() if k != "context"},
                ),
            )
            print(
                i,
                len(inputs),
                reply.get("done_reason"),
                round(reply["total_duration"] / 1e9, 2),
                flush=True,
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "questions", "documents", "models", "out"):
        p.add_argument(name, type=Path)
    compare(**vars(p.parse_args()))
