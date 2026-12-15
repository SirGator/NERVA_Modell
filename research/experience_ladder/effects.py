"""Crossed paired contrasts. Numeric criteria always use full precision."""

import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import numpy as np

from neural_scaling.fit_models import crossed, indices
from neural_scaling.runner import save
from selectivity.tables import write

from .study import ARMS, RULES

STEPS = {2: "_b", 3: "_c", 4: "_d", 5: "_d"}


def read(path):
    with gzip.open(path, "rt") as f:
        return list(csv.DictReader(f))


def evaluate(folder):
    summary, effects, gates = [], [], {}
    for group in ("one", "two"):
        runs = read(folder / group / "runs.csv.gz")
        data = defaultdict(list)
        for row in read(folder / group / "steps.csv.gz"):
            data[row["code"], int(row["step"]), row["arm"]].append(row)
        for (code, k, arm), rows in sorted(data.items()):
            if len(rows) != 32:
                raise ValueError("unbalanced design")
            summary.append(
                dict(
                    group=group,
                    code=code,
                    step=k,
                    arm=arm,
                    n=len(rows),
                    **{col: sum(int(r[col]) for r in rows) for col in list(rows[0])[7:]},
                )
            )
        for code in ("time", "cell"):
            for k, swap in STEPS.items():
                target = min(k, 4) - 1
                for metric in (
                    "joint",
                    "strict",
                    "untrained_allowed",
                    "kept_ab",
                    "kept_abc",
                    f"g{target}",
                    f"r{target}",
                ):
                    if metric.startswith("g") and k == 5:
                        continue
                    grids = {
                        arm: crossed(data[code, k, arm], lambda row, metric=metric: int(row[metric]))
                        for arm in ARMS
                    }
                    a, b = indices((8, 4), 4000, 8009)
                    for arm in RULES:
                        controls = [arm + swap, "frozen", "again", "random"]
                        if arm != "standard":
                            controls.append("standard")
                        for control in controls:
                            x = grids[arm] - grids[control]
                            lo, hi = np.quantile(
                                x[a[:, :, None], b[:, None, :]].mean(axis=(1, 2)), [0.025, 0.975]
                            )
                            effects.append(
                                {
                                    "group": group,
                                    "code": code,
                                    "step": k,
                                    "arm": arm,
                                    "control": control,
                                    "metric": metric,
                                    "delta": float(x.mean()),
                                    "lo": float(lo),
                                    "hi": float(hi),
                                }
                            )
        if len(runs) != 480:
            raise ValueError("missing runs")
        gates[group] = {}
        for step in (3, 5):
            contrasts = [
                e
                for e in effects
                if e["group"] == group
                and e["code"] == "time"
                and e["step"] == step
                and e["metric"] == "joint"
                and e["arm"] == "standard"
                and e["control"] != "again"
            ]
            if len(contrasts) != 3:
                raise ValueError("missing contrast")
            gates[group][str(step)] = {
                e["control"]: e["lo"] > 0
                and (e["delta"] >= 0.1 or e["control"] != "standard" + STEPS[step])
                for e in contrasts
            }
    gates["three"] = all(all(gates[g]["3"].values()) for g in ("one", "two"))
    gates["four"] = gates["three"] and all(all(gates[g]["5"].values()) for g in ("one", "two"))
    write(folder / "summary.csv", summary)
    write(folder / "effects.csv", effects)
    save(folder / "gates.json", gates)
    print(gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("results", type=Path)
    evaluate(p.parse_args().results)
