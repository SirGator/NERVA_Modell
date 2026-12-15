"""Cross tissue and stimulus seeds, holding the four probes per training history together."""

import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import numpy as np

from link_learning.analysis import check
from link_learning.effects import grid
from neural_scaling.fit_models import indices
from neural_scaling.runner import save
from selectivity.tables import write

from .study import DEGREES, SIZES, design


def estimate(x):
    a, b = indices(x.shape, 4000, 8109)
    lo, hi = np.quantile(x[a[:, :, None], b[:, None, :]].mean(axis=(1, 2)), [0.025, 0.975])
    return {"mean": float(x.mean()), "lo": float(lo), "hi": float(hi)}


def read(folder, table):
    with gzip.open(folder / (table + ".csv.gz"), "rt") as fp:
        yield from csv.DictReader(fp)


def contrast(group, norm, data):
    def score(k, arm="learn"):
        return grid(data[(k, norm, arm)], "strict")

    target = score(64)
    gates = {}
    effects = []
    for ref, control in [
        ("k8", score(8)),
        ("frozen", score(64, "frozen")),
        ("scramble", score(64, "scramble")),
    ]:
        stats = estimate(target - control)
        effects.append(dict(group=group, norm=norm, against=ref, **stats))
        gates[ref] = bool(stats["mean"] >= 0.25 and stats["lo"] > 0)
    return effects, gates


def total(rows, key):
    return sum(int(r[key]) for r in rows if r[key] != "")


def evaluate(folder):
    summary, effects, diagnostic, matrix = [], [], [], []
    gates = {}
    for group in ("screen", "one", "two"):
        runs = {r["id"]: r for r in read(folder / group, "runs")}
        check(set(runs) == {s["id"] for s in design(group)}, "incomplete series")
        cases, depth = defaultdict(list), defaultdict(list)
        for t in read(folder / group, "cases"):
            cases[t["id"]].append(t)
        for t in read(folder / group, "depth"):
            depth[t["id"], int(t["step"]), int(t["depth"])].append(t)
        tables = defaultdict(list)
        for r in runs.values():
            tables[
                tuple(int(r[k]) for k in ("n", "m", "width", "norm")) + (r["arm"], r["roles"])
            ].append(r)
        paired = {}
        by_point = {}
        for (n, m, width, norm, arm, roles), rows in sorted(tables.items()):
            fields = {
                "group": group,
                "n": n,
                "m": m,
                "k": m / n,
                "p": m / (n * (n - 1)),
                "width": width,
                "norm": norm,
                "arm": arm,
                "roles": roles,
            }
            values = [c for r in rows for c in cases[r["id"]]]
            scores = grid(values, "strict")
            check(scores.shape == ((4, 2) if group == "screen" else (8, 4)), "design axes")
            if group != "screen":
                paired[m // n, norm, arm] = values
            data = dict(
                **fields,
                sessions=len(rows),
                cases=len(values),
                **estimate(scores),
                **{
                    k: total(values, k)
                    for k in (
                        "strict",
                        "strict_prior",
                        "strict1",
                        "strict2",
                        "strict3",
                        "clean4",
                        "omit4",
                        "all16_clean",
                        "cut",
                        "sham",
                        "same_y",
                    )
                },
                cut_n=sum(c["cut"] != "" for c in values),
                sham_n=sum(c["sham"] != "" for c in values),
                same_y_n=sum(c["same_y"] != "" for c in values),
                spontaneous=sum(int(r["empty_spikes"]) > 0 for r in rows),
                **{
                    k: total(rows, k)
                    for k in (
                        "empty_spikes",
                        "targets",
                        "two_exc",
                        "eligible",
                        "potential",
                        "changed",
                        "spikes",
                        "changes",
                        "arrivals",
                    )
                },
                **{k: sum(float(r[k]) for r in rows) for k in ("initial_total", "final_total")},
            )
            summary.append(data)
            if group == "screen":
                for role in roles.split("+"):
                    if role in ("grid", "matched"):
                        by_point[n, m // n, role] = data
            for step in (0, 4):
                for d in (1, 2, 3):
                    trial = [a for r in rows for a in depth[r["id"], step, d]]
                    check(len(trial) == len(values), "depth denominator")
                    diagnostic.append(
                        dict(
                            **fields,
                            step=step,
                            depth=d,
                            cases=len(trial),
                            **{
                                k: total(trial, k)
                                for k in (
                                    "active",
                                    "target",
                                    "other",
                                    "margin",
                                    "coactive",
                                    "silent",
                                    "full",
                                    "correct",
                                )
                            },
                        )
                    )
        if group == "screen":
            for n in SIZES:
                for k in DEGREES:
                    point = {"n": n, "k": k, "possible": int(k < n)}
                    for role in ("grid", "matched"):
                        if k < n:
                            r = by_point[n, k, role]
                            point.update(
                                {role + "_" + key: r[key] for key in ("strict", "cases", "spontaneous")}
                            )
                    matrix.append(point)
        else:
            for norm in (0, 1):
                tests, flags = contrast(group, norm, paired)
                effects.extend(tests)
                gates[group + "_" + str(norm)] = flags
    gates["natural"] = all(all(gates[g + "_0"].values()) for g in ("one", "two"))
    gates["robust_to_initial_sum"] = gates["natural"] and all(
        all(gates[g + "_1"].values()) for g in ("one", "two")
    )
    for name, rows in [
        ("summary", summary),
        ("effects", effects),
        ("diagnostic", diagnostic),
        ("matrix", matrix),
    ]:
        write(folder / (name + ".csv"), rows)
    save(folder / "gates.json", gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    evaluate(p.parse_args().folder)
