"""Cross-check lateral inhibition, best-per-start threshold and identical pathway weights."""

from argparse import ArgumentParser
from collections import Counter
from math import comb
from pathlib import Path
from statistics import mean

import numpy as np

from .audit_temporal import audit as behavior
from .trials import read


def check(stats, values):
    if len(values) != 36:
        raise ValueError("unmatched start count")
    idx = np.random.default_rng(20261230).integers(36, size=(99999, 36))
    bounds = np.quantile(np.array(values)[idx].mean(axis=1), [0.05 / 6, 1 - 0.05 / 6])
    above = sum(v > 0.05 for v in values)
    tail = sum(comb(36, j) for j in range(37 - above)) / 2**36
    if (
        above != stats["above_minimum"]
        or stats["binomial_tail"] != tail
        or abs(mean(values) - stats["mean"]) > 1e-10
        or not np.allclose(stats["interval"], bounds, rtol=0, atol=1e-10)
    ):
        raise ValueError("different estimate")


def paired(rows):
    runs = {}
    for row in rows:
        meta = row["description"]
        for w, record in enumerate(row["records"]):
            s = (meta["seed"], w)
            runs.setdefault(s, {})[meta["name"]] = record["response"]
    changes = Counter()
    for data in runs.values():
        reference = data["paired"]
        for k in ("same", "cut", "no_gate", "no_motor", "constant"):
            other = data[k]
            for i, label in enumerate(("gate", "motor")):
                if reference["weights"][i] != other["weights"][i]:
                    changes[k + "_" + label] += 1
            if reference["training"] != other["training"]:
                changes[k + "_training"] += 1
        for k in ("same", "cut"):
            if reference["weights"][0] != data[k]["weights"][0]:
                raise ValueError("the inhibitory output affected its own afferents")
    return dict(changes, worlds=len(runs))


def audit(rows, estimates):
    result = behavior(rows, estimates)
    result["differences"] = paired(rows)
    best = []
    levels = range(104, 117, 2)
    hist = Counter({str(t): 0 for t in levels})
    delta = []
    unfamiliar = []
    for n in range(30460, 30496):
        table = estimates["starts"][str(n)]
        base = table["paired"]["new"]["full"]
        trials = {t: table["cut" if t == 108 else f"cut_{t}"]["new"]["full"] for t in levels}
        top = max(trials.values())
        hist[str(min(t for t, x in trials.items() if x == top))] += 1
        delta.append(base - trials[108])
        best.append(base - top)
        unfamiliar.append(
            table["paired"]["unfamiliar"]["exact"] - table["cut"]["unfamiliar"]["exact"]
        )
    if dict(hist) != estimates["best_cut_levels"]:
        raise ValueError("threshold ranking or tie break changed")
    for k, x in (("lateral", delta), ("thresholds", best), ("unfamiliar", unfamiliar)):
        check(estimates["primary"][k], x)
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(audit(read(args.archive), read(args.estimates)))
