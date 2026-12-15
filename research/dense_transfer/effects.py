"""Crossed bootstrap over whole four-path sessions."""

import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

from link_learning.analysis import check
from link_learning.effects import estimate, grid
from neural_scaling import runner as lab
from selectivity.tables import write

from .study import design


def rows(folder, kind):
    with gzip.open(folder / (kind + ".csv.gz"), "rt") as fp:
        yield from csv.DictReader(fp)


def totals(records, fields):
    return {f: sum(int(r[f]) for r in records) for f in fields}


def evaluate(folder):
    by_id = {s["id"]: s for s in design()}

    def group(r):
        s = by_id[r["id"]]
        return s["group"], s["overlap"], s["model"], s["arm"]

    runs, cases, depth, cuts = [defaultdict(list) for _ in range(4)]
    for r in rows(folder, "runs"):
        runs[group(r)].append(r)
    for r in rows(folder, "cases"):
        cases[group(r)].append(r)
    for r in rows(folder, "depth"):
        depth[group(r), r["view"], r["hop"]].append(r)
    for r in rows(folder, "probes"):
        if r["view"] in ("cut", "sham"):
            cuts[group(r), r["view"]].append(r)
    check(len(runs) == len(cases) == 26, "condition count")
    summary, effects, steps, interventions, gates = [], [], [], [], {}
    for key, rs in runs.items():
        subset = cases[key]
        check(len(rs) == 6 and len(subset) == 24, "denominator")
        context = dict(zip(("group", "overlap", "model", "arm"), key, strict=True))
        fields = list(subset[0])
        outcome = fields[fields.index("clean1") :]
        missing = sum(int(r["missing"]) for r in rs)
        r = dict(
            **context,
            n=24,
            **totals(subset, [k for k in outcome if k not in ("cut", "sham", "same_y")]),
            **totals(
                rs,
                [
                    "arrivals",
                    "spikes",
                    "changes",
                    "changed",
                    "blank_spikes",
                    "missing",
                    "eligible",
                    "targets",
                    "potential",
                ],
            ),
            initial_sum=sum(float(a["initial_total"]) for a in rs),
            final_sum=sum(float(a["final_total"]) for a in rs),
        )
        for field in ("cut", "sham", "same_y"):
            r[field] = None if missing else sum(int(a[field]) for a in subset)
        summary.append(r)
        for view in ("clean", "omit"):
            for hop in ("1", "2", "3"):
                obs = depth[key, view, hop]
                check(len(obs) == 24, "depth")
                steps.append(
                    dict(
                        **context,
                        view=view,
                        hop=hop,
                        n=len(obs),
                        **totals(
                            obs,
                            [
                                "active",
                                "shared",
                                "target",
                                "other",
                                "margin",
                                "coactive",
                                "silent",
                                "full",
                                "correct",
                            ],
                        ),
                    )
                )
        for view in ("cut", "sham"):
            obs = cuts[key, view]
            check(len(obs) == 24, "interventions")
            complete = [a for a in obs if not a["missing"]]
            interventions.append(
                dict(
                    **context,
                    view=view,
                    n=len(obs),
                    complete=len(complete),
                    **totals(complete, ["muted", "muted_exc", "cut_cells", "source_spikes"]),
                    weight_sum=sum(float(a["muted_weight"]) for a in complete),
                )
            )

        def effect(name, delta, context=context):
            est = estimate(delta)
            effects.append(dict(**context, contrast=name, **est))
            return est

        score = grid(subset, "strict_prior")
        effect("strict_prior", score)
        for field in ("clean4", "omit4"):
            effect(field, grid(subset, field))
        path = None
        if not missing:
            path = effect("sham_minus_cut", grid(subset, "sham") - grid(subset, "cut"))
        g, o, model, arm = key
        if model != "candidate" or arm != "learn":
            continue
        tests = {
            "minimum": bool(score.mean() >= 0.5),
            "same_y": r["same_y"] == 24,
            "path": bool(path and path["mean"] >= 0.25 and path["lo"] > 0),
        }
        for ctrl in ("ref", "matched") + (("frozen", "scramble") if o else ()):
            ctrlkey = (g, o, ctrl, "learn") if ctrl in ("ref", "matched") else (g, o, model, ctrl)
            diff = effect("minus_" + ctrl, score - grid(cases[ctrlkey], "strict_prior"))
            tests[ctrl] = bool(diff["mean"] >= 0.2 and diff["lo"] > 0)
        if o:
            effect("minus_disjoint", score - grid(cases[g, 0, model, arm], "strict_prior"))
        if o == 4:
            tests["passed"] = all(tests.values())
            gates[g] = tests
    write(folder / "summary.csv", summary)
    write(folder / "effects.csv", effects)
    write(folder / "steps.csv", steps)
    write(folder / "interventions.csv", interventions)
    lab.save(folder / "gates.json", gates)
    print(gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    evaluate(p.parse_args().folder)
