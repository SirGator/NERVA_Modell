"""Verify the learning timeline and the prespecified three controls for rule reversal."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

import numpy as np

from sensory_organization.trials import read

from .audit_reversal import audit as behavior


def pathways(data):
    group = defaultdict(dict)
    for row in data:
        d = row["description"]
        for w, r in enumerate(row["records"]):
            group[d["seed"], w][d["name"]] = r["response"]
    counts = Counter()
    for entry in group.values():
        core = entry["both"]
        if (
            core["training"][:96] != entry["original"]["training"]
            or core["training"] != entry["return"]["training"][:288]
        ):
            raise ValueError("unmatched learning prefixes")
        for a, b in (("after", "support"), ("both", "before")):
            for field in ("weights", "training", "tests"):
                name = f"{a}_{b}_{field}"
                counts[name] += entry[a][field] == entry[b][field]
    return dict(counts)


def audit(data, estimates):
    if len(data) != 240 or len(estimates["means"]) != 10:
        raise ValueError("wrong exposure count")
    result = behavior(data, estimates, range(30740, 30764))
    sample = np.random.default_rng(20261230).integers(24, size=(99999, 24))
    for k in ("support", "guard", "after"):
        gains = np.array(
            [
                round(18 * (s["both"]["reversed"] - s[k]["reversed"]))
                for s in estimates["starts"].values()
            ]
        )
        wins = int((gains >= 5).sum())
        p = sum(comb(24, j) for j in range(25 - wins)) / 2**24
        lower, upper = np.quantile(gains[sample].mean(axis=1) / 18, [1 / 120, 119 / 120])
        v = estimates["comparisons"][k]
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
            raise ValueError(("different paired comparison", k))
    return result | {"pathways": pathways(data)}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates)))
