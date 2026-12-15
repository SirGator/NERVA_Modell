"""Exploratory paired measurement after inspection of the original study."""

import argparse
import csv
import gzip
from collections import defaultdict
from itertools import product
from pathlib import Path

import numpy as np

from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, interval

from .analysis import check, probes, trajectory, write
from .study import SERIES, base


def verify_bounds(r, side):
    start = np.zeros(196)
    end = np.zeros(196)
    changed = dict(r["changed"])
    inhibitory = 0
    for i, pre in enumerate(r["sources"]):
        post = i // 48 if i < 196 * 48 else r["branches"][i - 196 * 48][1]
        initial = float(np.float32(0.065 if i < 192 * 48 else 0.013 if i < 196 * 48 else 1.7))
        k = pre if side == "Outgoing" else post
        start[k] += initial
        end[k] += changed.get(i, initial)
        inhibitory += int(i in changed and pre in r["inhibitory"])
    check(np.all(end <= 3 * start), "budget overshoot")
    check(r["budget"]["applications"] == 320, "wrong application count")
    return inhibitory


def evaluate(folder, out):
    with gzip.open(out / "sessions.csv.gz", "rt") as fp:
        controls = [r for r in csv.DictReader(fp) if r["arm"] == "loop"]
    tables = defaultdict(list)
    for series, ranges in SERIES.items():
        batches = defaultdict(list)
        batches["loop"] = [r for r in controls if r["series"] == series]
        src = folder / ("budget-" + series)
        manifest = lab.load(src / "manifest.json.gz")
        check(
            not lab.load(src / "failures.json") and len(manifest["jobs"]) == 36,
            "incomplete contrast",
        )
        for seed, family in product(*ranges):
            reference = lab.load(folder / series / f"{seed}-{family}-loop.json.gz")["result"]
            for side in ("Outgoing", "Incoming"):
                key = {"series": series, "seed": seed, "family": family, "arm": side}
                name = f"{seed}-{family}-{side}"
                expected = dict(base(seed, family), budget=side, habituation=False)
                record = lab.load(src / (name + ".json.gz"))
                r = record["result"]
                check(record["job"] == expected == manifest["jobs"][name], "budget request")
                check(record["output_sha"] == lab.digest(r), "result mismatch")
                check(
                    all(r[k] == reference[k] for k in ("sources", "branches", "inhibitory")),
                    "geometry",
                )
                check(r["checks"][0] == reference["checks"][0], "different starting state")
                n = verify_bounds(r, side)
                stats = dict(
                    key,
                    **trajectory(expected, r, key, tables),
                    **probes(expected, r, key, tables),
                    **r["budget"],
                    changed_inhibitory=n,
                    output_sha=record["output_sha"],
                )
                batches[side].append(stats)
                tables["sessions.csv.gz"].append(stats)
                tables["costs.csv"].append(dict(key, **record["cost"]))
        gate = True
        for arm in ("loop", "Incoming"):
            for name in ("joint", "final", "spikes", "owned"):

                def measure(row, name=name):
                    return float(row[name]) / (4 if name == "final" else 1)

                a = crossed(batches["Outgoing"], measure)
                b = crossed(batches[arm], measure)
                avg, lo, hi = interval(a - b)
                tables["effects.csv"].append(
                    {
                        "series": series,
                        "metric": name,
                        "arm": arm,
                        "pairs": a.size,
                        "outgoing": a.mean(),
                        "reference": b.mean(),
                        "mean_difference": avg,
                        "low": lo,
                        "high": hi,
                    }
                )
                if name == "joint":
                    gate &= avg >= 0.15
                if name == "final":
                    gate &= avg >= 0
        tables["gate.csv"].append({"series": series, "stabilized": int(gate)})
        lab.save(out / ("budget-" + series + ".json.gz"), manifest)
    for name, data in tables.items():
        write(out, "budget-" + name, data)
    print(tables["gate.csv"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    evaluate(args.folder, args.out)
