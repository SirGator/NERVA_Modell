"""Paired changes with resampling of graph and presentation axes. No simulation input."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from fixed_vision.analysis import LAYERS, require
from fixed_vision.effects import rows
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from selectivity.tables import write

from .study import STAGES, VIEWS


def uncertainty(x):
    a, b = indices(x.shape, 4000, 8007)
    crossed_values = x[a[:, :, None], b[:, None, :]].mean(axis=(1, 2))
    seeds = x[a, :].mean(axis=(1, 2))
    lo, hi = np.quantile(crossed_values, [0.025, 0.975])
    sl, sh = np.quantile(seeds, [0.025, 0.975])
    return {
        "delta": float(x.mean()),
        "lo": float(lo),
        "hi": float(hi),
        "seed_lo": float(sl),
        "seed_hi": float(sh),
    }


def report(root):
    by_key = defaultdict(list)
    labels = {}
    for r in rows(root / "trials.csv.gz"):
        identifiers = r["series"], r["mode"], r["arm"]
        labels[r["id"]] = identifiers
        by_key[(*identifiers, r["layer"], r["view"])].append(r)
    summary, effects, activity, gates = [], [], [], {}
    for (s, m, a, l, v), block in by_key.items():
        require(len(block) == 36, "missing trials")
        fields = list(block[0])
        totals = {
            k: sum(int(r[k]) for r in block)
            for k in fields
            if k not in ("id", "seed", "family", "series", "mode", "arm", "layer", "view")
        }
        summary.append(dict(series=s, mode=m, arm=a, layer=l, view=v, pairs=len(block), **totals))
    split = ("single", "depress", "varied", "C", "two") in by_key
    for series in ("single", "double") if split else ("one", "two"):
        passed = {}
        for view in (*VIEWS, "one_two"):
            for key in (
                "acquired",
                "rest",
                "late",
                "strict",
                "stable",
                "rest_separated",
                "rest_hamming",
            ):

                def measure(mode="depress", arm="varied", series=series, view=view, key=key):
                    return crossed(by_key[series, mode, arm, "C", view], lambda r: int(r[key]))

                for mode, arm in (
                    ("plain", "varied"),
                    ("depress", "frozen"),
                    ("depress", "repeat"),
                    ("depress", "solo"),
                    ("inhibit", "varied"),
                ):
                    if split and mode == "inhibit":
                        continue
                    diff = uncertainty(measure() - measure(mode, arm))
                    effects.append(
                        dict(series=series, view=view, metric=key, mode=mode, arm=arm, **diff)
                    )
                    if view == "two" and key == "acquired" and mode != "inhibit":
                        passed[mode + "_" + arm] = diff["lo"] > 0 and (
                            mode != "plain" or diff["delta"] >= 0.1
                        )
        gates[series] = passed
    gates["passed"] = all(all(v.values()) for v in gates.values())
    sums = defaultdict(Counter)
    pulse = defaultdict(Counter)
    for r in rows(root / "windows.csv.gz"):
        if r["stage"] not in STAGES:
            continue
        if split and r["stage"] == "rest" and r["view"] in ("two", "shift"):
            stats = pulse[r["id"]]
            if r["view"] == "two":
                stats["early"] += int((int(r["S"], 16) & ((1 << 64) - 1)).bit_count() >= 58)
                stats["saturated"] += int(int(r["S_active"]) >= 58)
            else:
                stats["silent"] += int(int(r["C_active"]) == 0)
        for layer in LAYERS:
            k = (*labels[r["id"]], layer, r["view"], r["stage"])
            n = int(r[layer + "_active"])
            sums[k].update(
                {
                    "images": 1,
                    "silent": int(n == 0),
                    "saturated": int(n >= 58),
                    "early_saturated": int((int(r[layer], 16) & ((1 << 64) - 1)).bit_count() >= 58),
                    "active": n,
                    "spikes": int(r[layer + "_spikes"]),
                    "dose": float(r["dose"]),
                }
            )
    for (s, m, a, l, v, stage), counts in sums.items():
        require(counts["images"] == 72, "missing probe")
        activity.append(dict(series=s, mode=m, arm=a, layer=l, view=v, stage=stage, **counts))
    if split:
        timing = []
        for (s, m, a, l, v), block in by_key.items():
            if l != "C" or v != "two" or s != "single":
                continue
            other = by_key["double", m, a, l, v]
            test = {}
            for metric in ("early", "saturated", "silent", "acquired"):

                def value(r, metric=metric):
                    return int(r[metric]) if metric == "acquired" else pulse[r["id"]][metric] / 2

                change = uncertainty(crossed(other, value) - crossed(block, value))
                timing.append(dict(mode=m, arm=a, metric=metric, **change))
                test[metric] = change
            if (m, a) == ("depress", "varied"):
                gates["temporal"] = {
                    "early": test["early"]["delta"] <= -0.20 and test["early"]["hi"] < 0,
                    "silent": test["silent"]["delta"] <= 0.10,
                    "acquired": test["acquired"]["delta"] >= 0.10 and test["acquired"]["lo"] > 0,
                }
                gates["temporal_passed"] = all(gates["temporal"].values())
        write(root / "timing.csv", timing)
    for name, table in (("summary", summary), ("effects", effects), ("activity", activity)):
        write(root / (name + ".csv"), table)
    lab.save(root / "gates.json", gates)
    print(gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    report(p.parse_args().folder)
