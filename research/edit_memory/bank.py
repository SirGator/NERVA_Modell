"""Build the response bank from lessons, then calculate anonymous query features."""

import argparse
from pathlib import Path

import numpy as np
from passage_memory import corpus as c
from document_memory import corpus as files
from . import activation, corpus


def prepare(folder, split, extra):
    ids = files.read(folder / (split + "-inputs.json"))
    lessons = ids["lessons"] + (files.read(folder / "extra.json") if extra else [])
    keys = files.read(folder / "keys.json")
    vectors = np.load(folder / "vectors.npy", allow_pickle=False)
    addrs = [i for i, _ in lessons]
    prompts = ids["queries"]
    bank = activation.Bank([keys[i] for i in addrs], vectors[addrs])
    events = bank.retrieve([keys[j] for j in prompts], vectors[prompts])
    c.check(
        all(
            e["exact"] is None or addrs[e["exact"]] == i
            for i, e in zip(prompts, events, strict=True)
        ),
        "inconsistent exact address",
    )
    return dict(n=len(lessons), responses=[a for _, a in lessons], events=events)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("split", choices=corpus.SPLITS)
    p.add_argument("out", type=Path)
    p.add_argument("--small", action="store_true")
    args = p.parse_args()
    result = prepare(args.folder, args.split, not args.small)
    files.write(args.out, result)
    print(args.split, len(result["events"]), result["n"], flush=True)
