"""Each invocation starts a separate process, never overwriting a past session."""
import argparse
from functools import partial
from itertools import product
import json
from pathlib import Path

from ..engine import digest
from . import bench
from .grammar import NUMBERS, LISTS
from .learner import extend_lists, investigate, learn, recall


def seed():
    return {
        "trays": learn(NUMBERS, [(1, y) for y in range(4)], bench.count),
        "ruler": learn(LISTS, [(i,) for i in (-2, 0, 1)], bench.scan, limit=2),
    }


def resume(parent):
    trays = list(product(range(4), repeat=2))
    def study(sensor):
        symbols = [r["input"][0] for r in parent["ruler"]["records"]]
        pairs = learn(LISTS, product(symbols, repeat=2), sensor, parent["ruler"])
        return investigate(LISTS, pairs, extend_lists(pairs), sensor)

    return dict(
        parent=digest(parent),
        grid=learn(NUMBERS, trays, bench.count, parent["trays"]),
        steps=learn(NUMBERS, trays, partial(bench.count, staggered=True), parent["trays"]),
        ruler=study(bench.scan),
        inverted=study(partial(bench.scan, bottom=True)),
    )


TYPES = {"grid": NUMBERS, "steps": NUMBERS, "ruler": LISTS, "inverted": LISTS}


def library(saved):
    return {key: recall(grammar, saved[key]) for key, grammar in TYPES.items()}


def write_new(path, data):
    with path.open("x") as f:
        json.dump(data, f, sort_keys=True, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--resume", type=Path)
    args = parser.parse_args()
    saved = resume(json.loads(args.resume.read_text())) if args.resume else seed()
    write_new(args.output, saved)
    for task, row in saved.items():
        if isinstance(row, dict):
            print(task, row["selected"], row["expansions"])
