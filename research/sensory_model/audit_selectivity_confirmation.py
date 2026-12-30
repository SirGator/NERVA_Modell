"""Audit pre-intervention identity, complete sign rotation and paired differences."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations
from math import comb
from pathlib import Path

import numpy as np

from sensory_organization.trials import read

from .audit_selectivity import SYMBOLS
from .audit_selectivity import audit as validate


def paired(result):
    def objective(r, k):
        return r["familiar"] if k == "original" else (r["familiar"] + r["novel"]) * 0.5

    indices = np.random.default_rng(20261230).integers(24, size=(99999, 24))
    for k in ("strict", "incoming", "original"):
        gains = []
        for z in result["starts"].values():
            gains.append(objective(z["output"], k) - objective(z[k], k))
        sample = np.array(gains)
        low, high = np.quantile(sample[indices].mean(axis=1), [1 / 120, 119 / 120])
        wins = int((sample > (-0.02 if k == "original" else 0.03) + 1e-12).sum())
        p = sum(comb(24, j) for j in range(25 - wins)) / 2**24
        v = result["comparisons"][k]
        if (
            v["n"] != 24
            or v["above_margin"] != wins
            or p != v["tail"]
            or v["positive"] != int((sample > 1e-10).sum())
            or v["negative"] != int((sample < -1e-10).sum())
            or not np.allclose(
                [low, high, sample.mean(), 59 / 60],
                [*v["interval"], v["mean"], v["coverage"]],
                atol=1.0e-10,
                rtol=0,
            )
        ):
            raise ValueError("incorrect comparison")


def role_scores(result):
    if Counter(result["assignments"].values()) != {"".join(c): 2 for c in combinations(SYMBOLS, 4)}:
        raise ValueError("unbalanced role rotation")
    for k in result["means"]:
        totals = defaultdict(list)
        for n, assign in result["assignments"].items():
            for case, hits in result["by_sign"][n][k].items():
                symbol = case.split("-")[1]
                kind = "familiar" if symbol in assign else "novel"
                totals[symbol, kind].append(hits)
        for (symbol, kind), v in totals.items():
            n = 120 if kind == "familiar" else 90
            if len(v) != n or abs(sum(v) / (28 * n) - result["roles"][k][symbol][kind]) > 1e-12:
                raise ValueError("incorrect role rates")


def audit(rows, x, rotate):
    seeds = range(30840, 30910) if rotate else range(30816, 30840)
    counts = validate(
        rows, x, seeds, ["original", "strict", "output", "incoming"], 30840 if rotate else None
    )
    if rotate:
        role_scores(x)
    else:
        paired(x)
    training = {}
    for row in rows:
        meta = row["description"]
        for w, r in enumerate(row["records"]):
            result = r["response"]
            key = meta["seed"], w
            state = result["training"], result["boundaries"], result["weights"]
            if training.setdefault(key, state) != state:
                raise ValueError("intervention affected practice")
    return counts | {"matched_histories": len(training)}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--rotate", action="store_true")
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates), a.rotate))
