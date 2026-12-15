"""Crossed paired effects. Each session contributes once per condition."""

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np

from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from selectivity.tables import write

from .analysis import read, require
from .study import design

CONTRASTS = [
    ("lateral", "lateral_frozen"),
    ("lateral", "lateral_again"),
    ("lateral", "random"),
    ("lateral", "lateral_shuffle"),
    ("pool", "free"),
    ("lateral_pool", "lateral_free"),
    ("share", "swap"),
    ("slow_gate", "near_fixed_29"),
    ("slow_check", "near_fixed_29"),
    ("slow_both", "near_fixed_29"),
    ("home32", "home128"),
]
METRICS = dict.fromkeys(
    (
        "separation",
        "gain",
        "robust_separation",
        "valid",
        "active",
        "new_a",
        "new_b",
        "robust_a",
        "robust_b",
        "robust_joint",
        "spent_50",
        "formed",
        "delay_changes",
    )
)
METRICS.update(
    retention=("robust_a", "new_a"), shared=("shared_post", "new_a"), loss=("lost_silent", "new_a")
)
B = 4000


def resample(rows):
    a, b = indices((8, 4), B, 7909)

    def sums(key):
        raw = crossed(rows, lambda r: float(r[key]))
        require(raw.shape == (8, 4), "incomplete axes")
        return np.r_[raw.sum(), raw[a[:, :, None], b[:, None, :]].sum(axis=(1, 2))]

    data = {name: sums(name) for name, ratio in METRICS.items() if not ratio}
    for name, pair in METRICS.items():
        if pair:
            num, den = pair
            data[name] = np.divide(
                sums(num), data[den], where=data[den] > 0, out=np.full(B + 1, np.nan)
            )
    for name, pair in METRICS.items():
        if not pair:
            data[name] /= 32
    return data


def interval(array):
    draws = array[1:][np.isfinite(array[1:])]
    lo, hi = np.quantile(draws, [0.025, 0.975]) if len(draws) else (None, None)
    return dict(
        delta=array[0] if np.isfinite(array[0]) else None, lo=lo, hi=hi, undefined=B - len(draws)
    )


def summarize(series, key, rows):
    n, k, arm = key
    skip = {"id", "group", "n", "common", "arm", "seed", "family"}
    totals = {}
    for col, val in rows[0].items():
        if col in skip or col.endswith("_sha") or val == "":
            continue
        totals[col] = sum(
            float(r[col])
            if col in ("early_separation", "separation", "gain", "robust_separation")
            else int(r[col])
            for r in rows
        )

    def fraction(num, den):
        return num / den if den else None

    return dict(
        group=series,
        n=n,
        common=k,
        arm=arm,
        sessions=len(rows),
        **totals,
        mean_s=totals["separation"] / len(rows),
        mean_gain=totals["gain"] / len(rows),
        retention=fraction(totals["robust_a"], totals["new_a"]),
        cost_per_success=fraction(totals["spent_50"], totals["robust_joint"]),
    )


def paired_grid(folder, group):
    grid = defaultdict(list)
    paired = {}
    for expected, row in zip(design(group), read(folder / group / "runs.csv.gz"), strict=True):
        require(all(str(v) == row[k] for k, v in expected.items()), "grid mismatch")
        arm = row["arm"]
        n, k = int(row["n"]), int(row["common"])
        grid[n, k, arm].append(row)
        key = (n, k, row["seed"], row["family"])
        if arm in (
            "lateral",
            "lateral_frozen",
            "lateral_aba",
            "lateral_again",
            "short",
            "lateral_shuffle",
            "lateral_lock",
            "lateral_free",
            "lateral_pool",
        ):
            require(
                paired.setdefault((key, "lateral"), row["initial_sha"]) == row["initial_sha"],
                "lateral group",
            )
        elif arm not in ("random", "forward", "feedback"):
            require(
                paired.setdefault((key, "fixed"), row["initial_sha"]) == row["initial_sha"],
                "fixed group",
            )
        if arm in (
            "fixed",
            "again",
            "slow_gate",
            "slow_check",
            "slow_both",
            "near_fixed_29",
            "far_fixed_29",
            "swap",
            "share",
            "lateral",
            "lateral_again",
        ):
            subset = "lateral" if arm.startswith("lateral") else "fixed"
            require(
                paired.setdefault((key, "prefix", subset), row["prefix_sha"]) == row["prefix_sha"],
                "pre-B drift",
            )
    return grid


def decide(effects, timing):
    intervention = "guard8" if timing else "lateral"

    def effect(metric, other):
        return next(
            r
            for r in effects
            if r["n"] == 256
            and r["common"] == 0
            and r["arm"] == intervention
            and r["control"] == other
            and r["metric"] == metric
        )

    def above(metric, other="fixed", cut=0):
        pair = effect(metric, other)
        return bool(pair["lo"] is not None and pair["lo"] > cut and pair["delta"] is not None)

    if timing:
        return dict(
            early=above("robust_joint", "lock"),
            separation=bool(effect("separation", "fixed")["delta"] >= 0.03 and above("separation")),
            joint=above("robust_joint", cut=-0.05),
            retention=above("retention", cut=-0.05),
            repeat=above("robust_joint", "guard8_again"),
            frozen=above("robust_joint", "frozen"),
        )
    return dict(
        separation=bool(effect("separation", "fixed")["delta"] >= 0.03 and above("separation")),
        gain=above("gain"),
        retention=above("retention", cut=-0.05),
        joint=bool(effect("robust_joint", "fixed")["delta"] >= 0),
        **{c: above("robust_joint", c) for c in ("random", "lateral_frozen", "lateral_again")},
    )


def analyze(folder, groups):
    summary, all_effects, gates = [], [], {}
    for group in groups:
        grid = paired_grid(folder, group)
        data = {k: resample(rows) for k, rows in grid.items()}
        effects = []
        for key, rows in grid.items():
            n, k, arm = key
            summary.append(summarize(group, key, rows))
            if arm != "fixed":
                pairs = ["fixed"]
            else:
                pairs = []
            if n == 256 and k == 0:
                pairs.extend(b for a, b in CONTRASTS if arm == a)
                if arm == "guard8":
                    pairs.extend(["lock", "guard8_again", "guard8_shuffle", "frozen", "guard8_short"])
                if arm.startswith("far_"):
                    pairs.append(arm.replace("far_", "near_"))
                if "_delay_" in arm:
                    pairs.append(arm.replace("_delay_", "_fixed_"))
            for other in pairs:
                for metric in METRICS:
                    diff = data[key][metric] - data[n, k, other][metric]
                    effects.append(
                        dict(
                            group=group,
                            n=n,
                            common=k,
                            arm=arm,
                            control=other,
                            metric=metric,
                            **interval(diff),
                        )
                    )
        all_effects.extend(effects)
        gates[group] = decide(effects, group.startswith("delay"))
    if set(groups) in ({"one", "two"}, {"delay1", "delay2"}):
        gates["passed"] = all(all(v.values()) for v in gates.values())
    write(folder / "summary.csv", summary)
    write(folder / "effects.csv", all_effects)
    lab.save(folder / "gates.json", gates)
    print(gates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--groups", nargs="+", default=["one", "two"])
    args = parser.parse_args()
    analyze(args.folder, args.groups)
