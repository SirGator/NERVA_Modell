"""Independently verify joint movement, missing images, identical practice and paired inference."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

import numpy as np

from sensory_organization.trials import read

from .audit_omission import audit as behavior


def old_circuit(training):
    for frame in training:
        yield [(t, m) for t, h in frame["events"] if (m := int(h, 16) % (1 << 640))]


def comparison(estimates, arm):
    gain = np.array(
        [
            s["predict"]["joint"]["full"] - s[arm]["joint"]["full"]
            for s in estimates["starts"].values()
        ]
    )
    sample = np.random.default_rng(20261230).integers(36, size=(99999, 36))
    lower, upper = np.quantile(gain[sample].mean(axis=1), [1 / 120, 119 / 120])
    above = int((gain > 0.05).sum())
    p = sum(comb(36, j) for j in range(37 - above)) / 2**36
    r = estimates["comparisons"][arm]
    if (
        r["n"] != 36
        or r["above_margin"] != above
        or not np.isclose(r["mean"], gain.mean())
        or not np.allclose([lower, upper], r["interval"], rtol=0, atol=1e-10)
        or p != r["tail"]
        or r["positive"] != int((gain > 1e-10).sum())
        or r["negative"] != int((gain < -1e-10).sum())
    ):
        raise ValueError(f"unmatched inference for {arm}")


def isolate(data):
    runs = defaultdict(dict)
    for row in data:
        meta = row["description"]
        for w, r in enumerate(row["records"]):
            runs[meta["seed"], w][meta["name"]] = r["response"]
    stats = Counter()
    for (seed, w), items in runs.items():
        ref = items["predict"]
        for k in ("inactive", "late", "same", "before", "after", "weak"):
            r = items[k]
            if r["weights"] != ref["weights"] or r["training"] != ref["training"]:
                raise ValueError(("changed training", seed, w, k))
        old = list(old_circuit(ref["training"]))
        for k in ("original", "locked", "unpaired"):
            r = items[k]
            if r["weights"][:2] != ref["weights"][:2] or old != list(old_circuit(r["training"])):
                raise ValueError(("changes outside regulator", seed, w, k))
            if k != "original" and any(wt > 0.00011 for wt in r["weights"][2]):
                raise ValueError("unexpected weight gain without teaching")
        for k in ("after", "before", "inactive", "late", "no_lateral"):
            stats[k + "_exact_trace"] += items[k]["tests"] == ref["tests"]
        for k in ("locked", "unpaired", "after", "late", "inactive"):
            stats[k + "_old_trace"] += list(old_circuit(items[k]["tests"])) == list(
                old_circuit(items["original"]["tests"])
            )
        for frame in ref["training"]:
            if any((int(h, 16) >> 640) & 0xFFFFFFFF and t != 7501 for t, h in frame["events"]):
                raise ValueError("unexpected training response of prediction neurons")
        for j, task in enumerate(ref["tests"][:-1]):
            bits = next((int(h, 16) >> 672 & 3 for t, h in task["events"] if t == 7351), 0)
            if bits == 3:
                raise ValueError("simultaneous conflicting votes")
            kind = "single" if 192 <= j < 240 else "pair" if 72 <= j < 144 else None
            if kind:
                stats[kind + "_decided"] += bool(bits)
                stats[kind + "_right"] += bits == 1 << ((j % 2) ^ w)
    return dict(stats, worlds=len(runs))


def audit(data, estimates):
    if set(estimates["starts"]) != set(map(str, range(30600, 30636))) or len(data) != 540:
        raise ValueError("incomplete cohort")
    totals = behavior(data, estimates)
    for key in ("inactive", "retuned", "late"):
        comparison(estimates, key)
    return totals | {"pathways": isolate(data)}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates)))
