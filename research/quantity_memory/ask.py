"""Englische Fragen zum vorgegebenen Absatz mit den Lesern aus LR-0066."""

import argparse
import os
import json
from pathlib import Path
from event_memory.network import load_net
from revision_memory.ask import prepare
from revision_memory.extract import suggest
from .candidates import OPS
from .predict import predict, winner, pieces
from .arithmetic import choose


def read(binary, revision, reader, study, items):
    a = suggest(binary, load_net(reader / "spans", "adapted"), items)
    b = suggest(binary, load_net(revision / "extract", "extract"), items)
    rows = predict(binary, load_net(study / "net", "latent"), items, a, b, full=False)
    return [winner(r) for r in rows]


def answer(binary, revision, reader, study, arithmetic, items):
    answers = read(binary, revision, reader, study, items)
    short = (
        choose(binary, arithmetic, items, [r["answer"] for r in answers])
        if arithmetic
        else [None] * len(items)
    )
    for q, r, s in zip(items, answers, short, strict=True):
        if s and s["selected"]:
            yield dict(question=q["question"], source="short", **s["raw"])
        else:
            yield dict(
                question=q["question"],
                source="paragraph",
                op=OPS[r["op"]],
                answer=r["answer"],
                inputs=pieces(q, r["sites"]),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, key in [
        ("binary", "LAB"),
        ("revision", "REVISION"),
        ("reader", "READER"),
        ("study", "QUANTITIES"),
        ("arithmetic", "ARITHMETIC"),
    ]:
        value = os.getenv("NERVA_" + key)
        parser.add_argument(
            "--" + name, default=value, type=Path, required=not value and name != "arithmetic"
        )
    parser.add_argument("text")
    parser.add_argument("questions", nargs="+")
    args = vars(parser.parse_args())
    x = prepare(args.pop("text"), args.pop("questions"), "paragraph")
    for row in answer(**args, items=x):
        print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
