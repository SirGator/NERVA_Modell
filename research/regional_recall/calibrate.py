"""Run local threshold calibration and two frozen-graph controls."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import json
import subprocess
import numpy as np
from regionalization.trial import dump, save, ensure
from .trial import MODES, SIZES, lessons

SEEDS = range(28031, 28039)
DISTURBED = range(29031, 29039)
DELAYS = (1, 4, 16)
LAYOUTS = ("original", "constant", "local", "permuted")


def permutation(seed, n):
    return np.random.default_rng(seed + 800000).permutation(n)


def run(job):
    binary, out, seed, n = job
    header, probes, pairs = lessons(seed, n)
    header["permutation"] = permutation(seed, n).tolist()
    probes["delays"] = DELAYS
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
        [(a["name"], a["layout"], a["delay"]) for a in answers]
        == list(product(MODES, LAYOUTS, DELAYS)),
        "missing schedule",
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
    parser.add_argument("--disturbance", action="store_true")
    args = parser.parse_args()
    starts = DISTURBED if args.disturbance else SEEDS
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(
            pool.map(
                run,
                ((args.binary.resolve(), args.out, seed, n) for n, seed in product(SIZES, starts)),
            )
        )


if __name__ == "__main__":
    main()
