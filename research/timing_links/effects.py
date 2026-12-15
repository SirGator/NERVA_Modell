"""Crossed uncertainty over network and assignment, never over individual paths."""

import argparse
from collections import defaultdict
from pathlib import Path

from link_learning.analysis import check
from link_learning.effects import estimate, grid
from neural_scaling import runner as lab
from selectivity.tables import write

from .analysis import CLOCKS, rows
from .study import design


def evaluate(folder):
    cases = defaultdict(list)
    sessions = defaultdict(list)
    by_id = {}
    for s, record in zip(design(), rows(folder / "runs.csv.gz"), strict=True):
        check(all(str(v) == record[k] for k, v in s.items()), "run ID")
        by_id[s["id"]] = s
        sessions[s["group"], s["condition"], s["arm"]].append(record)
    for r in rows(folder / "cases.csv.gz"):
        check(all(str(v) == r[k] for k, v in by_id[r["id"]].items()), "case ID")
        cases[r["group"], r["condition"], r["arm"], r["clock"]].append(r)
    check(len(cases) == len(sessions) * 2, "both clocks")
    summary, effects, trials = [], [], []

    def effect(group, condition, arm, clock, contrast, x):
        estimate_ = estimate(x)
        effects.append(
            dict(
                group=group,
                condition=condition,
                arm=arm,
                clock=clock,
                contrast=contrast,
                **estimate_,
            )
        )
        return estimate_

    for (group, cond, arm), runs in sessions.items():
        n = len(runs)
        for clock in CLOCKS:
            rs = cases[group, cond, arm, clock]
            check(len(rs) == 4 * n, "four cases")
            metrics = list(rs[0])[list(rs[0]).index("clean1") :]
            summary.append(
                dict(
                    group=group,
                    condition=cond,
                    arm=arm,
                    clock=clock,
                    n=4 * n,
                    **{k: sum(int(r[k]) for r in rs) for k in metrics},
                    empty_n=5 * n,
                    empty_response=sum(int(r[clock + "_blank"]) for r in runs),
                    **{
                        k: sum(int(r[k]) for r in runs)
                        for k in (
                            "inputs",
                            "spikes",
                            "changes",
                            "arrivals",
                            "adjustments",
                            "delayed",
                            "accelerated",
                            "total_delta_us",
                            "abs_delta_us",
                        )
                    },
                )
            )
            primary = grid(rs, "strict_prior")
            for outcome in ("strict_prior", "clean4", "omit4"):
                effect(group, cond, arm, clock, outcome, grid(rs, outcome))
            if clock == "window":
                effect(
                    group,
                    cond,
                    arm,
                    clock,
                    "window_minus_point",
                    primary - grid(cases[group, cond, arm, "point"], "strict_prior"),
                )
            if arm == "learn" and cond not in ("base", "anchor"):
                effect(
                    group,
                    cond,
                    arm,
                    clock,
                    "minus_base",
                    primary - grid(cases[group, "base", "learn", clock], "strict_prior"),
                )
            if arm in ("learn", "adaptive", "ledger", "delay_only"):
                effect(
                    group, cond, arm, clock, "sham_minus_cut", grid(rs, "sham") - grid(rs, "cut")
                )
    gates = {}
    for group in ("fresh1", "fresh2"):
        for clock in CLOCKS:
            for cond, threshold in (("base", 0.5), ("compound", 0.25), ("dynamic", None)):
                if cond == "dynamic" and clock != "window":
                    continue
                dynamic = cond == "dynamic"
                arm = "adaptive" if dynamic else "learn"
                rs = cases[group, cond, arm, clock]
                primary = grid(rs, "strict_prior")
                criteria = {}
                controls = (
                    ("ledger", "permuted", "delay_only")
                    if dynamic
                    else ("frozen", "scramble", "break1")
                )
                for ctrl in controls:
                    delta = primary - grid(cases[group, cond, ctrl, clock], "strict_prior")
                    est = effect(group, cond, arm, clock, "minus_" + ctrl, delta)
                    criteria[ctrl] = bool(
                        est["mean"] >= (0.1 if dynamic else 0.2) and est["lo"] > 0
                    )
                if not dynamic:
                    criteria["minimum"] = bool(primary.mean() >= threshold)
                    criteria["same_y"] = bool(grid(rs, "same_y").min() == 1)
                    swapped = cases[group, cond, "swap1", clock]
                    est = effect(
                        group,
                        cond,
                        "swap1",
                        clock,
                        "changed_minus_old",
                        grid(swapped, "clean4") - grid(swapped, "old_clean"),
                    )
                    criteria["swap"] = bool(est["mean"] >= 0.25 and est["lo"] > 0)
                    path = estimate(grid(rs, "sham") - grid(rs, "cut"))
                    criteria["path"] = bool(path["mean"] >= 0.25 and path["lo"] > 0)
                criteria["passed"] = all(criteria.values())
                gates[f"{group}_{cond}_{clock}"] = criteria
    cuts = defaultdict(list)
    for r in rows(folder / "probes.csv.gz"):
        s = by_id[r["id"]]
        if r["view"] in ("cut", "sham"):
            cuts[s["group"], s["condition"], s["arm"], r["view"]].append(r)
    for (group, condition, arm, view), cases_ in cuts.items():
        check(len(cases_) == 4 * len(sessions[group, condition, arm]), "cuts")
        trials.append(
            dict(
                group=group,
                condition=condition,
                arm=arm,
                view=view,
                n=len(cases_),
                **{
                    k: sum(int(r[k]) for r in cases_)
                    for k in ("muted", "muted_exc", "source_spikes", "spikes")
                },
                muted_weight=sum(float(r["muted_weight"]) for r in cases_),
            )
        )
    write(folder / "summary.csv", summary)
    write(folder / "effects.csv", effects)
    write(folder / "cuts.csv", trials)
    lab.save(folder / "gates.json", gates)
    print(gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    evaluate(p.parse_args().folder)
