"""Independently verify recruitment on asynchronous input and paired timing effects."""

from argparse import ArgumentParser
from math import comb
from pathlib import Path

import numpy as np

from sensory_organization.trials import read

from .audit_orienting import audit as validate


def paired(result):
    indices = np.random.default_rng(20261230).integers(24, size=(99999, 24))
    for k in ("early", "trigger", "memory", "recovery"):
        # The two meanings share 156 physical schedules.
        gains = np.array(
            [
                round(312 * (s["joint"]["edge"]["identical"] - s[k]["edge"]["identical"]))
                for s in result["starts"].values()
            ]
        )
        lo, hi = np.quantile(gains[indices].mean(axis=1) / 312, [1 / 160, 159 / 160])
        wins = int(np.sum(gains >= 79))
        p = sum(comb(24, j) for j in range(25 - wins)) / 2**24
        v = result["comparisons"][k]
        if (
            v["n"] != 24
            or v["above_margin"] != wins
            or p != v["tail"]
            or v["positive"] != int((gains > 0).sum())
            or v["negative"] != int((gains < 0).sum())
            or not np.allclose(
                [lo, hi, gains.mean() / 312, 79 / 80],
                [*v["interval"], v["mean"], v["coverage"]],
                atol=1.0e-10,
                rtol=0,
            )
        ):
            raise ValueError("incorrect timing comparison")


def audit(rows, x):
    names = ("joint", "early", "trigger", "memory", "recovery")
    counts = validate(rows, x, range(30970, 30994), names)
    paired(x)
    return counts


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates)))
