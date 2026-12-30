"""Independently verify alignment and confirmatory paired differences."""

from argparse import ArgumentParser
from itertools import product
from math import comb
from pathlib import Path

import numpy as np

from sensory_organization.trials import read

from .audit_pacing import audit as validate


def paired(result):
    indices = np.random.default_rng(20261230).integers(24, size=(99999, 24))
    for mode, k in product(("offset", "scatter"), ("direct", "brief")):
        scores = np.array(
            [
                round(18 * (s["buffer"][mode]["full"] - s[k][mode]["full"]))
                for s in result["starts"].values()
            ]
        )
        low, high = np.quantile(scores[indices].mean(axis=1) / 18, [1 / 160, 159 / 160])
        wins = int((scores >= 10).sum())
        p = sum(comb(24, j) for j in range(25 - wins)) / 2**24
        v = result["comparisons"][f"{mode}-{k}"]
        if (
            v["n"] != 24
            or v["above_margin"] != wins
            or p != v["tail"]
            or v["positive"] != int((scores > 0).sum())
            or v["negative"] != int((scores < 0).sum())
            or not np.allclose(
                [low, high, scores.mean() / 18, 79 / 80],
                [*v["interval"], v["mean"], v["coverage"]],
                atol=1.0e-10,
                rtol=0,
            )
        ):
            raise ValueError("incorrect timing comparison")


def audit(rows, x):
    counts = validate(rows, x, range(30930, 30954), ("direct", "buffer", "brief"))
    paired(x)
    return counts


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates)))
