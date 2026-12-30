"""Independently verify per-case transitions and the three confirmatory tests."""

from argparse import ArgumentParser
from math import comb
from pathlib import Path

import numpy as np

from sensory_organization.trials import read

from .audit_omission import cases
from .audit_retention import audit as behavior


def tests(estimates):
    sample = np.random.default_rng(20261230).integers(24, size=(99999, 24))
    for label, a, b in (
        ("recovery", "SSS-only-prediction", "SSS"),
        ("location", "SSS-only-prediction", "SSS-only-gate"),
        ("preservation", "SSSSSS-each", "SSSSSS-late"),
    ):
        gains = np.array(
            [
                s[a]["full"].bit_count() - s[b]["full"].bit_count()
                for s in estimates["masks"].values()
            ]
        )
        lower, upper = np.quantile(gains[sample].mean(axis=1) / 18, [1 / 120, 119 / 120])
        # Two or more additional complete cases exceed 10 percentage points.
        wins = int((gains >= 2).sum())
        p = sum(comb(24, j) for j in range(25 - wins)) / 2**24
        v = estimates["comparisons"][label]
        if (
            v["n"] != 24
            or v["above_margin"] != wins
            or p != v["tail"]
            or v["positive"] != int((gains > 0).sum())
            or v["negative"] != int((gains < 0).sum())
            or not np.allclose(
                [lower, upper, gains.mean() / 18], [*v["interval"], v["mean"]], atol=1e-10, rtol=0
            )
        ):
            raise ValueError(("incorrect paired statistic", label))


def audit(data, estimates):
    if len(data) != 384 or len(estimates["means"]) != 16:
        raise ValueError("incomplete set of conditions")
    counts = behavior(data, estimates, range(30700, 30724))
    masks = {}
    for row in data:
        info = row["description"]
        verdict = cases(row)
        key = info["name"]
        scope = masks.setdefault(str(info["seed"]), {})
        scope[key] = {
            k: int("".join(str(int(b)) for b in reversed(verdict[k])), 2) for k in ("full", "exact")
        }
    if masks != estimates["masks"]:
        raise ValueError("incorrect per-pair results")
    tests(estimates)
    return counts


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates)))
