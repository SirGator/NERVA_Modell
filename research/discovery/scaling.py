"""Reproduce the protocol in SCALING.md. All scoring happens after discovery."""
import csv
from functools import cache
from itertools import product
import random
import sys

from . import language as lang, worlds
from .engine import Inconclusive, discover
from .train import NUMBER_INPUTS

CATALOG = lang.arithmetic()
TRANSFER = [xy for xy in product(range(16), repeat=2) if max(xy) >= 4]
COUNTS = (16, 48, 96, 160, 230)
WIDTHS = (1, 2, 4)
SEEDS = range(617001, 617017)


@cache
def correct(program, bits):
    if program is None:
        return 0
    cap = (1 << bits) - 1
    return sum(min(lang.number(program, (x, y)), cap) == x * y for x, y in TRANSFER)


def trial(programs, width, seed, copies=1):
    def sensor(value):
        return min(15, value) >> (4 - width)

    def predict(p, xy):
        return sensor(lang.number(p, xy))

    try:
        result = discover(programs * copies, NUMBER_INPUTS, predict,
                          lambda xy: sensor(worlds.boxes(xy)))
        history, final = result["history"], result["program"]
    except Inconclusive as error:
        history, final = error.history, None
    # A missing survivor after round k gives no answer at k or later.
    snapshots = [r["selected"] for r in history[:3]]
    snapshots.extend([None] * (3 - len(snapshots)))
    return dict(seed=seed, programs=len(programs), copies=copies,
                neurons=2 * (len(programs) * copies + 1), input_bits=width,
                available=int(any(correct(p, 8) == len(TRANSFER) for p in programs)),
                abstained=int(final is None), observations=len(history) + int(final is None),
                **{f"after_{i}": correct(p, 8) for i, p in enumerate(snapshots, 1)},
                **{f"out_{b}": correct(final, b) for b in (4, 6, 8)})


def samples():
    for seed in SEEDS:
        order = list(range(len(CATALOG)))
        random.Random(seed).shuffle(order)
        for size in COUNTS:
            subset = [CATALOG[i] for i in sorted(order[:size])]
            for width in WIDTHS:
                yield trial(subset, width, seed)
    for copies in (1, 2, 4):
        yield trial(CATALOG, 4, "control", copies)


if __name__ == "__main__":
    rows = samples()
    first = next(rows)
    writer = csv.DictWriter(sys.stdout, fieldnames=first.keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerow(first)
    writer.writerows(rows)
