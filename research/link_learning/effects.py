"""Cross the two independent design axes and retain each four-case bundle."""

import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import numpy as np

from neural_scaling.fit_models import crossed, indices
from neural_scaling.runner import save
from selectivity.tables import write


def grid(rows, field):
    # Within one run all four cues share a tissue, a map and the entire history.
    sessions = defaultdict(list)
    for r in rows:
        sessions[r["id"]].append(r)
    if any(sorted(int(x["cue"]) for x in v) != list(range(4)) for v in sessions.values()):
        raise ValueError("unbalanced bundles")
    return crossed(
        [v[0] for v in sessions.values()], lambda r: sum(int(a[field]) for a in sessions[r["id"]]) / 4
    )


def estimate(x):
    a, b = indices(x.shape, 4000, 8059)
    lo, hi = np.quantile(x[a[:, :, None], b[:, None, :]].mean(axis=(1, 2)), [0.025, 0.975])
    return {"mean": float(x.mean()), "lo": float(lo), "hi": float(hi)}


def evaluate(folder):
    summary, effects, gates = [], [], {}
    for series in ("one", "two", "overlap1", "overlap2"):
        extra = series.startswith("overlap")
        with gzip.open(folder / series / "cases.csv.gz", "rt") as fp:
            tables = defaultdict(lambda: defaultdict(list))
            for r in csv.DictReader(fp):
                tables[int(r.get("overlap", 0)), r.get("input_only") == "True"][r["arm"]].append(r)
        if len(tables) != (5 if extra else 1):
            raise ValueError("incomplete design")
        for (k, initial), data in tables.items():
            context = {"group": series, "overlap": k, "input_only": int(initial)}
            checks = {}
            for arm, rows in data.items():
                if len(rows) != (72 if extra else 128):
                    raise ValueError("wrong denominator")
                metrics = list(rows[0])[list(rows[0]).index("clean1") :]
                summary.append(
                    dict(
                        **context,
                        arm=arm,
                        n=len(rows),
                        **{field: sum(int(r[field]) for r in rows) for field in metrics},
                    )
                )

            def contrast(name, x, context=context):
                est = estimate(x)
                effects.append(dict(**context, contrast=name, **est))
                return bool(est["mean"] >= 0.25 and est["lo"] > 0)

            primary = grid(data["learn"], "strict")
            effects.append(dict(**context, contrast="strict", **estimate(primary)))
            checks["minimum"] = bool(primary.mean() >= 0.5)
            for control in ["frozen", "scramble"] + ([] if extra else ["break0", "break1", "break2"]):
                checks[control] = contrast(control, primary - grid(data[control], "strict"))
            if not extra:
                for arm in ("swap1", "swap2"):
                    checks[arm] = contrast(
                        arm, grid(data[arm], "clean4") - grid(data[arm], "old_clean")
                    )
                checks["path"] = contrast(
                    "sham_minus_cut", grid(data["learn"], "sham") - grid(data["learn"], "cut")
                )
                checks["first"] = bool(grid(data["learn"], "same_y").min() == 1)
            if not extra or (k == 4 and not initial):
                gates[series] = checks
    gates["main"] = all(all(gates[g].values()) for g in ("one", "two"))
    gates["overlap"] = all(all(gates[g].values()) for g in ("overlap1", "overlap2"))
    write(folder / "summary.csv", summary)
    write(folder / "effects.csv", effects)
    save(folder / "gates.json", gates)
    print(gates)


def common(folder):
    summary, effects, gates = [], [], {}
    for series in ("common1", "common2"):
        data = defaultdict(list)
        with gzip.open(folder / series / "cases.csv.gz", "rt") as fp:
            for r in csv.DictReader(fp):
                data[r["train"], r["test"], r["arm"]].append(r)
        if len(data) != 8 or any(len(v) != 72 for v in data.values()):
            raise ValueError("incomplete common design")
        for (train, test, arm), rows in data.items():
            summary.append(
                dict(
                    group=series,
                    train=train,
                    test=test,
                    arm=arm,
                    n=len(rows),
                    **{
                        field: sum(int(r[field]) for r in rows)
                        for field in (
                            "clean1",
                            "clean2",
                            "clean4",
                            "omit4",
                            "strict1",
                            "strict2",
                            "strict",
                        )
                    },
                )
            )
        gates[series] = {}
        for test in ("all", "exclusive"):
            for treatment, control in (
                ("exclusive", "all"),
                ("exclusive", "reduced"),
                ("all", "reduced"),
            ):
                delta = grid(data[treatment, test, "learn"], "strict") - grid(
                    data[control, test, "learn"], "strict"
                )
                est = estimate(delta)
                effects.append(dict(group=series, train=treatment, control=control, test=test, **est))
                if test == "all" and treatment == "exclusive":
                    gates[series][control] = bool(est["mean"] >= 0.1 and est["lo"] > 0)
    gates["passed"] = all(all(arm.values()) for arm in gates.values())
    write(folder / "common.csv", summary)
    write(folder / "common_effects.csv", effects)
    save(folder / "common_gates.json", gates)
    print(gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("results", type=Path)
    folder = p.parse_args().results
    evaluate(folder)
    common(folder)
