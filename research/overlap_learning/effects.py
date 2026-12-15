"""Crossed session bootstrap and explicit activity checks. No trial reweighting."""

import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import numpy as np

from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from selectivity.tables import write

from .schedule import LEVELS
from .study import check


def load(folder, name):
    with gzip.open(folder / (name + ".csv.gz"), "rt") as fp:
        return list(csv.DictReader(fp))


def estimate(matrix):
    a, b = indices(matrix.shape, 4000, 8209)
    draws = matrix[a[:, :, None], b[:, None, :]].mean(axis=(1, 2))
    low, high = np.quantile(draws, [0.025, 0.975])
    return {"mean": float(matrix.mean()), "lo": float(low), "hi": float(high)}


def collect(results, series, refined):
    rows = defaultdict(list)
    for folder in [results / series, results / "fine" / series] if refined else [results / series]:
        cases = defaultdict(list)
        for c in load(folder, "cases"):
            cases[c["id"]].append(c)
        weights = {w["id"]: w for w in load(folder, "weights")}
        for r in load(folder, "runs"):
            obs = cases.pop(r["id"])
            check(sorted(int(x["cue"]) for x in obs) == list(range(4)), "unbalanced session")
            r["scores"] = {q: sum(int(c[q]) for c in obs) for q in list(obs[0])[5:]}
            r["connections"] = weights.pop(r["id"])
            rows[r["geometry"], int(r["k"]), r["arm"]].append(r)
        check(not cases and not weights, "orphan cases")
    hashes = defaultdict(set)
    inputs = defaultdict(set)
    for block in rows.values():
        for r in block:
            hashes[r["seed"]].add(r["graph"])
            inputs[r["request"]].add(r["output"])
    check(
        all(len(x) == 1 for x in (*hashes.values(), *inputs.values())), "pairing or repeated input"
    )
    return rows


def summary(series, key, rows):
    geo, k, arm = key
    n = 4 * len(rows)
    check(n == (48 if series == "screen" else 72), "wrong denominator")
    t = {q: sum(r["scores"][q] for r in rows) for q in rows[0]["scores"]}
    y = {
        q: sum(int(r[q]) for r in rows)
        for q in (
            "active",
            "silent",
            "high",
            "spikes",
            "arrivals",
            "changes",
            "input_pulses",
            "empty_spikes",
        )
    }
    w = {}
    for cat in ("paired", "rival", "shared"):
        edges = sum(int(r["connections"][cat]) for r in rows)
        z = sum(float(r["connections"][cat + "_weight"]) for r in rows)
        w[cat + "_edges"] = edges
        w[cat + "_mean"] = z / edges if edges else None
    return dict(
        series=series,
        geometry=geo,
        k=k,
        arm=arm,
        plus=rows[0]["plus"],
        n=n,
        ex_x=rows[0]["ex_x"],
        ex_target=rows[0]["ex_target"],
        fixed4_possible=int(int(rows[0]["ex_target"]) >= 4),
        omit_collision=int(int(rows[0]["ex_x"]) <= 4),
        clean_collision=int(int(rows[0]["ex_x"]) == 0),
        **t,
        **y,
        nonquiet=sum(int(r["empty_spikes"]) > 0 for r in rows),
        activity=y["active"] / n / 256,
        p_silent=y["silent"] / n,
        p_high=y["high"] / n,
        **w,
    )


def grid(runs, metric):
    return crossed(runs, lambda r: r["scores"][metric] / 4)


def compare(folder, groups, refined):
    totals, effects, activities, gates = [], [], [], {}
    for series in groups:
        rows = collect(folder, series, refined)
        results = {key: summary(series, key, block) for key, block in rows.items()}
        totals.extend(results.values())
        for key, block in rows.items():
            effects.append(
                {
                    "series": series,
                    "geometry": key[0],
                    "k": key[1],
                    "arm": key[2],
                    "comparison": "absolute",
                    "metric": "strict",
                    **estimate(grid(block, "strict")),
                }
            )

        def pair(a, b, name, series=series, rows=rows, results=results):
            block = rows[a]
            baseline = rows[b]
            fields = ("activity", "p_silent", "p_high")
            gap = {q: results[a][q] - results[b][q] for q in fields}
            matched = all(abs(d) <= 0.03 + 1e-12 for d in gap.values())
            info = {"series": series, "geometry": a[0], "k": a[1], "arm": a[2], "comparison": name}
            activities.append(dict(**info, **gap, within=matched))
            estimates = {}
            for metric in ("strict", "clean", "relative", "strict1", "strict2", "strict_quiet"):
                x = grid(block, metric) - grid(baseline, metric)
                stats = estimate(x)
                estimates[metric] = stats
                effects.append(dict(**info, metric=metric, **stats))
            return estimates["strict"], matched

        focus = ("all", 4, "local")
        checks = {}
        for arm in ["ref", "high", "matched", "frozen", "scramble", "charge", "short"]:
            eff, matched = pair(focus, ("all", 4, arm), "local_minus_" + arm)
            if arm in ("ref", "high", "matched", "frozen", "scramble"):
                cutoff = 0.25 if arm in ("frozen", "scramble") else 0.1
                checks[arm] = eff["mean"] >= cutoff and eff["lo"] > 0
                if arm == "matched":
                    checks["activity"] = matched
        if refined:
            pair(focus, ("all", 4, "fine"), "local_minus_fine")
        if series != "screen":
            gates[series] = checks
        for arm in ("short", "charge", "high"):
            pair(("all", 4, arm), ("all", 4, "ref"), arm + "_minus_ref")
        for k in LEVELS if series == "screen" else (4, 8):
            ref = ("all", k, "ref")
            if k != 4:
                pair(("all", k, "local"), ref, "local_minus_ref")
            if k and (series == "screen" or k == 4):
                pair(("x", k, "ref"), ref, "x_minus_all")
            if series == "screen":
                pair(("all", k, "level"), ("all", 0, "ref"), "level_minus_zero")
                if refined and k >= 4:
                    pair(("all", k, "fine_level"), ("all", 0, "ref"), "fine_level_minus_zero")
                if k != 8:
                    pair(("eight", k, "ref"), ("all", 8, "ref"), "eight_minus_common8")
        for geo, k in [("twelve", 0), ("noise", 4), ("all", 0)]:
            pair((geo, k, "ref"), ("all", 4, "ref"), geo + "_minus_common4")
    if set(groups) == {"one", "two", "screen"}:
        gates["passed"] = all(all(x.values()) for x in gates.values())
        write(folder / "summary.csv", totals)
        write(folder / "effects.csv", effects)
        write(folder / "activity.csv", activities)
        lab.save(folder / "gates.json", gates)
    return totals, gates


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("results", type=Path)
    p.add_argument("--provisional", action="store_true")
    a = p.parse_args()
    _, g = compare(a.results, ("screen", "one", "two"), not a.provisional)
    print(g)
