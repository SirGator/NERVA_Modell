"""Crossed activity, transfer and learning summaries, separately by validation series."""

import argparse
from collections import defaultdict
from itertools import product
from pathlib import Path

import numpy as np

from fixed_vision.analysis import require
from neural_scaling.fit_models import crossed, indices
from neural_scaling.runner import save
from selectivity.tables import write

from .study import STAGES, rows

ACTIVITY = [
    f"{l}_{v}_{m}" for l, v, m in product("SC", ("shift", "two"), ("silent", "saturated", "active"))
]
PRIMARY = ("joint", "S_two_saturated", "C_shift_silent", "rest", "acquired")


def estimate(x):
    a, b = indices(x.shape, 4000, 8409)
    lo, hi = np.quantile(x[a[:, :, None], b[:, None, :]].mean(axis=(1, 2)), [0.025, 0.975])
    return {"mean": float(x.mean()), "lo": float(lo), "hi": float(hi)}


def evaluate(folder):
    groups = defaultdict(list)
    byid = {}
    for run in rows(folder / "runs.csv.gz"):
        key = run["series"], run["model"], run["arm"], int(run["dose"])
        groups[key].append(run)
        byid[run["id"]] = key
    require(len(groups) == 58 and len(byid) == 928, "session count")
    responses = defaultdict(list)
    for r in rows(folder / "responses.csv.gz"):
        responses[r["id"]].append(r)
    secondary = defaultdict(list)
    for r in rows(folder / "scores.csv.gz"):
        secondary[*byid[r["id"]], r["layer"], r["view"]].append(r)
    cuts = defaultdict(list)
    for r in rows(folder / "windows.csv.gz"):
        if r["muted"]:
            cuts[*byid[r["id"]], r["phase"]].append(r)

    summary, effects, gates, match, signals, probes = [], [], {}, [], [], []

    def grid(key, measure):
        return crossed(groups[key], lambda x: float(x[measure]))

    def add(key, outcome, comparison, delta):
        series, model, arm, dose = key
        est = estimate(delta)
        effects.append(
            dict(
                series=series,
                model=model,
                arm=arm,
                dose=dose,
                outcome=outcome,
                comparison=comparison,
                **est,
            )
        )
        return est

    for key, runs in groups.items():
        series, model, arm, dose = key
        ids = [r["id"] for r in runs]
        obs = [a for uid in ids for a in responses[uid]]
        require(len(runs) == 16 and len(obs) == 32, "denominator")
        for r in runs:
            pair = responses[r["id"]]
            require(sorted(x["side"] for x in pair) == ["0", "1"], "pair")
            r["joint"] = sum(int(x["stable"]) for x in pair) / 2
            for k in ACTIVITY:
                r[k] = sum(int(x[k]) for x in pair) / (6 * 64 if k.endswith("_active") else 6)
        total = dict(
            series=series,
            model=model,
            arm=arm,
            dose=dose,
            pairs=16,
            **{
                k: sum(int(r[k]) for r in runs)
                for k in (
                    *STAGES,
                    "acquired",
                    "strict",
                    "spikes",
                    "arrivals",
                    "weight_changes",
                    "prior",
                    "blank_spikes",
                )
            },
            motifs=32,
            **{"joint_" + k: sum(int(r[k]) for r in obs) for k in (*STAGES, "stable")},
            images=96,
            **{k: sum(int(r[k]) for r in obs) for k in obs[0] if k[1:2] == "_"},
            max_threshold_error=max(float(r["threshold_error"]) for r in runs),
        )
        summary.append(total)
        for k in PRIMARY:
            add(key, k, "absolute", grid(key, k))
        if runs[0]["layout"] == "feedback":
            for phase in ("rest", "late"):
                for label in ("i", "c"):
                    p = phase + "_cut_" + label
                    block = cuts[*key, p]
                    require(len(block) == 64, "cut denominator")
                    probes.append(
                        dict(
                            series=series,
                            model=model,
                            arm=arm,
                            dose=dose,
                            phase=p,
                            probes=64,
                            **{
                                k: sum(int(r[k]) for r in block)
                                for k in ("muted", "muted_exc", "muted_source_spikes")
                            },
                            weight=sum(float(r["muted_weight"]) for r in block)
                            if phase == "late"
                            else None,
                            changed_t=sum(int(r[p + "_T_changed"]) for r in runs),
                            changed_c=sum(int(r[p + "_C_changed"]) for r in runs),
                            pairs=16,
                            transfer=sum(int(r[p + "_transfer"]) for r in runs),
                        )
                    )
    for (series, model, arm, dose, layer, view), rs in secondary.items():
        require(len(rs) == 16, "transfer count")
        signals.append(
            dict(
                series=series,
                model=model,
                arm=arm,
                dose=dose,
                layer=layer,
                view=view,
                pairs=len(rs),
                **{
                    k: sum(int(r[k]) for r in rs)
                    for k in (
                        *STAGES,
                        "rest_separated",
                        "rest_collision",
                        "late_separated",
                        "late_collision",
                        "lost",
                        "gain",
                        "stable",
                        "acquired",
                        "strict",
                    )
                },
            )
        )
    for series, model in product(("one", "two"), ("field", "combined", "slow")):
        key = series, model, "varied", 2
        test = {}
        for metric in PRIMARY:
            x = grid(key, metric)
            delta = add(
                key, metric, "minus_nested", x - grid((series, "nested", "varied", 2), metric)
            )
            if metric == "joint":
                test["joint"] = bool(x.mean() >= 0.25 and delta["mean"] >= 0.15 and delta["lo"] > 0)
            if metric in ("S_two_saturated", "C_shift_silent"):
                test[metric] = bool(delta["mean"] <= -0.10)
            if model == "combined":
                for ctrl in ("slow", "field"):
                    add(key, metric, "minus_" + ctrl, x - grid((series, ctrl, "varied", 2), metric))
        if model == "slow":
            continue
        test["regulation"] = all(test.values())
        learning = {"minimum": bool(grid(key, "acquired").mean() >= 0.25)}
        static = "static_slow" if model == "combined" else "static"
        for m, a in ((model, "repeat"), (model, "frozen"), (static, "frozen")):
            ctrl = series, m, a, 2
            activity = {k: float(grid(key, k).mean() - grid(ctrl, k).mean()) for k in ACTIVITY}
            distance = max(map(abs, activity.values()))
            match.append(
                dict(
                    series=series,
                    model=model,
                    control=m + "_" + a,
                    **activity,
                    max_abs=distance,
                    matched=int(distance <= 0.1),
                )
            )
            for measure in ("joint", "rest", "acquired"):
                delta = add(
                    key, measure, "minus_" + m + "_" + a, grid(key, measure) - grid(ctrl, measure)
                )
                if measure == "acquired":
                    learning[m + "_" + a] = bool(delta["mean"] >= 0.15 and delta["lo"] > 0)
            if m == static:
                test["matched"] = distance <= 0.10
        test["learning"] = all(learning.values())
        test["adjusted_learning"] = test["learning"] and test["matched"]
        effect = add(
            key,
            "rest",
            "cut_i_minus_cut_c",
            grid(key, "rest_cut_i_transfer") - grid(key, "rest_cut_c_transfer"),
        )
        test["feedback"] = bool(effect["mean"] >= 0.15 and effect["lo"] > 0)
        gates[series + "_" + model] = dict(**test, components=learning)
    save(folder / "gates.json", gates)
    for name, table in (
        ("summary", summary),
        ("effects", effects),
        ("matching", match),
        ("transfer", signals),
        ("cuts", probes),
    ):
        write(folder / (name + ".csv"), table)
    print(gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    evaluate(p.parse_args().folder)
