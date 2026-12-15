"""Prespecified contrasts, with each four-case acquisition history kept together."""

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np

from dense_transfer.effects import rows
from link_learning.analysis import check
from link_learning.effects import grid
from neural_scaling.fit_models import indices
from neural_scaling.runner import save
from selectivity.tables import write


def estimate(x):
    check(x.shape == (6, 4), "unbalanced crossed design")
    a, b = indices(x.shape, 4000, 8409)
    lo, hi = np.quantile(x[a[:, :, None], b[:, None, :]].mean(axis=(1, 2)), [0.025, 0.975])
    return {"mean": float(x.mean()), "lo": float(lo), "hi": float(hi)}


def count(rs, keys):
    return {k: sum(int(r[k]) for r in rs) for k in keys.split()}


def evaluate(folder):
    summary, contrasts, depth = [], [], []
    gates = {}
    for group in ("one", "two"):
        runs, cases, stage = defaultdict(list), defaultdict(list), defaultdict(list)
        by_id = {}
        for r in rows(folder / group, "runs"):
            key = int(r["overlap"]), r["model"], r["arm"], int(r["every"])
            runs[key].append(r)
            by_id[r["id"]] = key
        for r in rows(folder / group, "cases"):
            cases[by_id[r["id"]]].append(r)
        for r in rows(folder / group, "depth"):
            stage[by_id[r["id"]], r["view"], int(r["hop"])].append(r)
        check(len(cases) == 14, "conditions")
        for key, data in cases.items():
            first = runs[key][0]
            ctx = {
                "group": group,
                "overlap": key[0],
                "model": key[1],
                "arm": key[2],
                "every": key[3],
                "factor": first["factor"],
                "protect": first["protect"],
            }
            check(len(data) == 96 and len(runs[key]) == 24, "cases")
            summary.append(
                dict(
                    **ctx,
                    sessions=24,
                    cases=96,
                    **count(
                        data,
                        "strict_prior strict strict1 strict2 strict3 clean4 omit4 all16_clean direct all_direct isolated_only cut sham same_y",
                    ),
                    **count(
                        runs[key], "blank_spikes affected edited spikes arrivals changed changes ticks"
                    ),
                    **{
                        k: sum(float(r[k]) for r in runs[key])
                        for k in ("initial_total", "final_total", "removed")
                    },
                    **estimate(grid(data, "strict_prior")),
                )
            )
            for v in ("clean", "omit"):
                for h in range(1, 4):
                    responses = stage[key, v, h]
                    check(len(responses) == 96, "depth denominator")
                    depth.append(
                        dict(
                            **ctx,
                            view=v,
                            hop=h,
                            cases=96,
                            **count(
                                responses,
                                "active shared target other margin coactive silent full correct",
                            ),
                        )
                    )

        def score(side="out", o=4, arm="learn", field="strict_prior", every=6, table=cases):
            return grid(table[o, side, arm, every], field)

        primary = score()
        checks = {}

        def add(name, x, threshold=None, *, lower=True, ctx=group, flags=checks):
            stats = estimate(x)
            contrasts.append(dict(group=ctx, contrast=name, **stats))
            if threshold is not None:
                flags[name] = stats["mean"] >= threshold and (not lower or stats["lo"] > 0)

        add("base", primary - score("base"), 0.10)
        for control in ("frozen", "scramble"):
            add(control, primary - score(arm=control), 0.10)
        add("disjoint", score(o=0) - score("base", 0), -0.05, lower=False)
        add("direct", (score(field="direct") - score("base", field="direct")) / 3, -0.05, lower=False)
        add("path", score(field="sham") - score(field="cut"), 0.1, lower=False)
        checks["unchanged_first"] = bool((score(field="same_y") == 1).all())
        for control in ("in", "both", "sparse", "depress"):
            add(control, primary - score(control))
        for t in (1, 22):
            add("cadence_" + str(t), primary - score(every=t))
        add("half_shared", score(o=8) - score("base", 8))
        gates[group] = checks
    gates["pass"] = all(all(v.values()) for v in gates.values())
    write(folder / "summary.csv", summary)
    write(folder / "effects.csv", contrasts)
    write(folder / "steps.csv", depth)
    save(folder / "gates.json", gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    evaluate(p.parse_args().folder)
