"""Paired crossed resampling over graph starts and stimulus families."""
import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import numpy as np
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from .study import ARMS, COHORTS, ENTRY_ARMS, EXTRA
from .tables import write

COMPARISONS = [
    ("swap", "both"), ("swap", "random"), ("swap", "repeat"),
    ("swap", "frozen"), ("swap", "fixed"), ("fixed", "repeat_fixed"),
    ("both", "fixed"), ("add", "fixed"), ("prune", "fixed"),
    ("both", "add"), ("both", "prune"),
]
ENTRY_COMPARISONS = [
    ("swap_share", "swap_four"), ("swap_share", "swap_full"), ("swap_share", "fixed"),
    ("swap_share", "repeat_share"), ("swap_four", "swap_full"), ("swap_four", "fixed"),
    ("add_share", "add_four"), ("add_share", "add_full"), ("add_share", "fixed"),
    ("add_four", "add_full"), ("add_four", "fixed"), ("fixed", "repeat_fixed"),
]
METRICS = {
    "robust_joint": None, "held_joint": None, "new_b": None, "robust_b": None,
    "uninterrupted": "new_a", "first_both": "new_a", "first_silent": "new_a",
    "first_reverse": "new_a", "post_both": "new_a", "post_a": "new_a",
    "held_a": "new_a", "robust_a": "new_a", "b16_active": None,
    "formed": None, "pruned": None, "demand": None, "spent": None,
}


def read(path):
    with gzip.open(path, "rt") as buf:
        return list(csv.DictReader(buf))


def interval(diff):
    finite = diff[1:][np.isfinite(diff[1:])]
    bounds = np.quantile(finite, [0.025, 0.975]) if len(finite) else [None, None]
    return dict(delta=float(diff[0]) if np.isfinite(diff[0]) else None,
                lo=float(bounds[0]) if len(finite) else None, hi=float(bounds[1]) if len(finite) else None, undefined=4000 - len(finite))


def samples(rows, key, denominator=None):
    data = crossed(rows, lambda r: float(r[key]))
    a, b = indices(data.shape, 4000, 7807)

    def totals(matrix):
        return np.r_[matrix.sum(), matrix[a[:, :, None], b[:, None, :]].sum(axis=(1, 2))]

    base = crossed(rows, lambda r: float(r[denominator])) if denominator else np.ones(data.shape)
    den = totals(base)
    return np.divide(totals(data), den, where=den > 0, out=np.full(4001, np.nan))


def contrasts(groups, entry):
    by_metric = METRICS.copy()
    if entry:
        by_metric.update(entry_mass="formed", entry_k="formed", entry_below_three="formed")
    for key, den in by_metric.items():
        values = {arm: samples(groups[arm], key, den) for arm in groups}
        for arm, control in (ENTRY_COMPARISONS if entry else COMPARISONS):
            if den == "formed" and (arm in ("fixed", "repeat_fixed") or control == "fixed"):
                continue
            yield dict(metric=key, denominator=den or "sessions", arm=arm, control=control,
                       **interval(values[arm] - values[control]))
        if entry:
            continue
        # Difference of the two effects of adding contacts, with and without pruning.
        interaction = values["both"] - values["prune"] - values["add"] + values["fixed"]
        yield dict(metric=key, denominator=den or "sessions", arm="formation_x_pruning",
                   control="factorial", **interval(interaction))
    if entry:
        return
    for arm in ("add", "both", "swap", "random"):
        for stem in ("restored", "both_to_a", "silenced", "lost_a"):
            change = (samples(groups[arm], "cut_new_" + stem, "new_a")
                      - samples(groups[arm], "cut_old_" + stem, "new_a"))
            yield dict(metric="cut_" + stem, denominator="new_a", arm=arm,
                       control="matched_old", **interval(change))


def report(folder, entry=False):
    sessions = read(folder / "runs.csv.gz")
    steps = read(folder / "steps.csv.gz")
    grouped = defaultdict(list)
    for row in sessions:
        grouped[row["cohort"], row["arm"]].append(row)
    traces = defaultdict(list)
    labels = {row["id"]: (row["cohort"], row["arm"]) for row in sessions}
    for step in steps:
        traces[(*labels[step["id"]], int(step["step"]))].append(step)
    results, effects, curves, gates = [], [], [], {}
    for cohort in (EXTRA if entry else ("one", "two", "debian")):
        groups = {}
        for arm in (ENTRY_ARMS if entry else ARMS):
            rows = grouped[cohort, arm]
            groups[arm] = sorted(rows, key=lambda row: (int(row["seed"]), int(row["family"])))
            if len(rows) != len(COHORTS[cohort][0]) * len(COHORTS[cohort][1]):
                raise ValueError("unbalanced design")
            totals = {}
            for key, value in rows[0].items():
                if key in ("id", "cohort", "arm", "n", "family", "seed") or key.endswith("_sha") or not value:
                    continue
                number = float if "." in value or "e" in value else int
                totals[key] = sum(number(r[key]) for r in rows)
            results.append(dict(cohort=cohort, arm=arm, sessions=len(rows), **totals))
            for i in range(1, 17):
                seq = traces[cohort, arm, i]
                if len(seq) != len(rows):
                    raise ValueError("incomplete B trajectory")
                curves.append(dict(cohort=cohort, arm=arm, step=i,
                                   **{k: sum(int(r[k]) for r in seq) for k in seq[0] if k not in ("id", "step")}))
        for result in contrasts(groups, entry):
            effects.append(dict(cohort=cohort, **result))
        if entry:
            primary = {e["metric"]: e for e in effects if e["arm"] == "swap_share"
                       and e["control"] == "swap_four" and e["cohort"] == cohort}
            gates[cohort] = {
                "less_both": primary["first_both"]["hi"] < 0,
                "more_robust": primary["robust_joint"]["lo"] > 0,
            }
        elif cohort != "debian":
            primary = {e["control"]: e for e in effects
                       if e["metric"] == "robust_joint" and e["arm"] == "swap" and e["cohort"] == cohort}
            gates[cohort] = {
                "benefit": primary["both"]["delta"] >= 0.10 and primary["both"]["lo"] > 0,
                "timing": primary["random"]["lo"] > 0,
                "controls": all(primary[c]["lo"] > 0 for c in ("repeat", "frozen")),
            }
    gates["passed"] = all(all(v.values()) for v in gates.values())
    write(folder / "summary.csv", results)
    write(folder / "effects.csv", effects)
    write(folder / "curves.csv", curves)
    lab.save(folder / "gates.json", gates)
    print(gates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--entry", action="store_true")
    args = parser.parse_args()
    report(args.folder, args.entry)
