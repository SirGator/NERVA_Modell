"""Cross-check raw native events, budget actions and the unchanged LR-0081 measurements."""

import argparse
import shutil
from collections import defaultdict
from pathlib import Path

from dense_transfer.analysis import parse
from dense_transfer.effects import rows
from link_learning.analysis import check
from neural_scaling import runner as lab
from selectivity.tables import write

from .study import LAB, SIDES, design, task


def validate_budget(s, r):
    request = task(s)
    native = r["result"]
    log = r["budget"]
    check(
        lab.digest(request) == r["input"]
        and lab.digest({"native": native, "budget": log}) == r["output"],
        "control hash",
    )
    ticks = range(s["every"], 207, s["every"]) if request["job"]["plastic"] else []
    check(
        [(e["at"], e["index"]) for e in log]
        == [(i * 32000, j) for i in ticks for j in range(len(request["limits"]))],
        "cadence",
    )
    check(
        all(
            0 <= e["after"] <= e["before"] and 0 <= e["removed"] and 0 <= e["limited"] <= s["n"]
            for e in log
        ),
        "increase",
    )
    # Independent row sums using the contact ordering in the saved graph.
    if log:
        edges = native["src"]
        changed = dict(native["changed"])
        degree = s["m"] // s["n"]
        initial = native["initial"][0]
        for rule in request["limits"]:
            start = [0.0] * s["n"]
            final = [0.0] * s["n"]
            for idx, source in enumerate(edges):
                holder = source if rule["side"] == "Outgoing" else idx // degree
                start[holder] += initial
                final[holder] += changed.get(idx, initial)
            # If no plasticity happened after the final tick, all caps must still hold.
            last = log[-1]["at"]
            if not any(e["changes"] and e["at"] >= last for e in native["events"]):
                check(
                    all(x <= y * s["factor"] + 1e-5 for x, y in zip(final, start, strict=True)),
                    "publication",
                )
    return [dict(id=s["id"], side=request["limits"][e["index"]]["side"], **e) for e in log]


def analyze(source, folder, group, picks=None):
    raw = source / group
    jobs = list(design(group, picks))
    check(
        not lab.load(raw / "failures.json") and lab.load(raw / "manifest.json.gz")["jobs"] == jobs,
        "missing runs",
    )
    archived = {r["id"]: r for r in rows(LAB / "dense_transfer/results", "runs")}
    tables = defaultdict(list)
    graphs, starts = {}, {}
    for s in jobs:
        r = lab.load(raw / (s["id"] + ".json.gz"))
        budget = validate_budget(s, r)
        data = parse(s, r, graphs)
        row = data["runs"][0]
        row.update(
            physical_request=r["input"],
            physical_output=r["output"],
            affected=sum(e["limited"] for e in budget),
            edited=sum(e["changed"] for e in budget),
            removed=sum(e["removed"] for e in budget),
            ticks=len(budget),
        )
        key = s["seed"], s["family"], s["overlap"], s["m"], s["model"] == "depress"
        check(starts.setdefault(key, row["prefix"]) == row["prefix"], "unpaired prefix")
        check(not row["missing"], "pending cut")
        if group == "archive":
            prior = "one" if s["seed"] == 81501 else "two"
            old = "ref" if s["model"] == "sparse" else "candidate"
            ref = archived[f"{prior}-{s['seed']}-{s['family']}-{s['overlap']}-{old}-learn"]
            check(
                row["output"] == ref["output"] and row["request"] == ref["request"], "archive changed"
            )
        for c in data["cases"]:
            c["direct"] = sum(c[f"link{i}_at4"] for i in range(3))
            c["all_direct"] = int(c["direct"] == 3)
            c["isolated_only"] = int(c["all_direct"] and not c["clean4"])
        for k, records in data.items():
            tables[k].extend(records)
        if budget:
            tables["budgets"].extend(budget)
    folder.mkdir(parents=True)
    for k, data in tables.items():
        write(folder / (k + ".csv.gz"), data)
    shutil.copyfile(raw / "manifest.json.gz", folder / "manifest.json.gz")
    print(group, len(tables["runs"]), "sessions", len(tables["cases"]), "cases", flush=True)
    if group == "calibration":
        select(folder, tables["cases"])


def select(folder, cases):
    ranking = defaultdict(list)
    for c in cases:
        ranking[c["model"], c["factor"], c["protect"]].append(c)
    points = []
    for (model, factor, protect), data in ranking.items():
        check(len(data) == 24, "pilot denominator")
        points.append(
            dict(
                model=model,
                factor=factor,
                protect=protect,
                cases=len(data),
                **{
                    k: sum(r[k] for r in data)
                    for k in ("strict_prior", "omit4", "clean4", "direct", "all_direct", "sham", "cut")
                },
            )
        )

    def order(r):
        return tuple(r[k] for k in ("strict_prior", "omit4", "clean4", "direct", "factor")) + (
            -r["protect"],
        )

    chosen = {}
    for side in SIDES:
        best = max((r for r in points if r["model"] == side), key=order)
        chosen[side] = [best["factor"], best["protect"]]
    lab.save(folder / "selection.json", chosen)
    write(folder / "ranking.csv", points)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("groups", nargs="+")
    a = p.parse_args()
    for g in a.groups:
        analyze(
            a.source,
            a.folder / g,
            g,
            lab.load(a.folder / "calibration/selection.json") if g in ("one", "two") else None,
        )
