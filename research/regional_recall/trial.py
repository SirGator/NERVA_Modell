"""Factorial histories and counterfactual queries for regional recall."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product, combinations
from pathlib import Path
import json
import subprocess
import numpy as np
from regionalization.trial import dump, save, ensure

SEEDS = range(27031, 27039)
BUDGET = range(30031, 30039)
SIZES = (1024, 4096, 16384)
WIDTH = 12
MODES = "ABD"
DELAYS = (0, 1, 2, 4)
DRIVES = ("integrate", "coincide")
TRAIN = 32
TEST = 16
SIGNS = 10
CHANNELS = 128
BLOCKS = 16
GRID = np.array(list(product(range(4), range(4), range(2))))
LEFT, RIGHT, CUE = GRID.T
ANSWER = np.where(CUE == 0, LEFT, RIGHT)
FLIP = (RIGHT * 4 + LEFT) * 2 + CUE


def pack(lines):
    bits = np.ascontiguousarray(lines.T)
    return np.packbits(bits, axis=1, bitorder="little").view("<u8").T


def blocks(lines):
    return pack(lines).tolist()


def world(seed):
    rng = np.random.default_rng(seed)
    codes = rng.permutation(CHANNELS)
    photos = codes[:120].reshape(SIGNS, 12)
    shapes = np.array(list(combinations(range(12), 9)))
    # Reserve distinct renderings before generating any development examples.
    order = np.stack([rng.permutation(len(shapes)) for _ in range(SIGNS)])

    def render(k, t):
        return photos[k, shapes[order[k, t]]]

    presentations = np.zeros((BLOCKS * 64, CHANNELS), np.uint8)
    for i, k in enumerate(rng.permutation(np.arange(BLOCKS * 64) % SIGNS)):
        presentations[i, render(k, rng.integers(TEST, len(shapes)))] = 1
        presentations[i, rng.choice(codes[120:])] = 1
    patterns = np.zeros((TRAIN + TEST, SIGNS, CHANNELS), np.uint8)
    for t, k in product(range(TRAIN + TEST), range(SIGNS)):
        pos = (t + TEST) % (TRAIN + TEST)
        patterns[t, k, render(k, pos)] = 1
    held = rng.permutation(4).reshape(2, 2)
    return presentations, patterns, held


def receptors(seed, n):
    ensure(n % CHANNELS == 0, "unbalanced sensory surface")
    return np.random.default_rng(seed + 100000).permutation(np.arange(n) % CHANNELS)


def heldout(pairs):
    return np.logical_or.reduce(
        [((LEFT == a) & (RIGHT == b)) | ((LEFT == b) & (RIGHT == a)) for a, b in pairs]
    )


def lessons(seed, n):
    development, patterns, pairs = world(seed)
    ids = receptors(seed, n)
    header = dict(seed=seed, width=WIDTH, windows=blocks(development[:, ids]))
    prev = (patterns[:, LEFT] | patterns[:, 4 + RIGHT]).reshape(-1, CHANNELS)
    cue = patterns[:, 8 + CUE].reshape(-1, CHANNELS)
    history = pack(prev)[:, ids]
    last = pack(cue)[:, ids]
    complete = np.eye(4, dtype=np.uint8)[ANSWER]
    withheld = complete * (~heldout(pairs))[:, None]
    teaching = dict(
        complete=blocks(np.tile(complete, (2, 1)))[0], withheld=blocks(np.tile(withheld, (2, 1)))[0]
    )
    rows = [dict(history=a.tolist(), cue=b.tolist()) for a, b in zip(history, last, strict=True)]
    probes = dict(
        lessons=[dict(input=v, **teaching) for v in rows[: TRAIN // 2]],
        tests=rows[TRAIN // 2 :],
        delays=list(DELAYS),
    )
    return header, probes, pairs


def launch(item):
    binary, out, seed, n = item
    header, probes, pairs = lessons(seed, n)
    raw = subprocess.run(
        [binary],
        input=dump(header) + b"\n" + dump(probes) + b"\n",
        check=True,
        stdout=subprocess.PIPE,
    )
    parsed = [json.loads(line) for line in raw.stdout.splitlines()]
    graphs = parsed[: len(MODES)]
    answers = parsed[len(MODES) :]
    ensure([r["name"] for r in graphs] == list(MODES), "missing networks")
    ensure(
        [(r["name"], r["delay"], r["drive"]) for r in answers]
        == list(product(MODES, DELAYS, DRIVES)),
        "missing answers",
    )
    save(
        out / f"{seed}_{n}.gz",
        dict(seed=seed, n=n, pairs=pairs.tolist(), graphs=graphs, answers=answers),
    )
    print(seed, n, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=3)
    parser.add_argument("--budget", action="store_true")
    args = parser.parse_args()
    starts = BUDGET if args.budget else SEEDS
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(
            pool.map(
                launch,
                ((args.binary.resolve(), args.out, seed, n) for n, seed in product(SIZES, starts)),
            )
        )


if __name__ == "__main__":
    main()
