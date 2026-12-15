"""Post-hoc error decomposition for each response time, without changing any score."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from selectivity.tables import write

from .analysis import cells, evidence, regions
from .effects import load
from .study import check


def evaluate(folder):
    counts = defaultdict(Counter)
    for series in ("one", "two"):
        for source in (folder / series, folder / "fine" / series):
            runs = {
                r["id"]: r for r in load(source, "runs") if r["geometry"] == "all" and r["k"] == "4"
            }
            groups = {}
            for key, r in runs.items():
                unique, _, _ = regions(dict(r, family=int(r["family"]), k=4))
                groups[key] = [[cells(x) for x in group] for group in unique]
            cases = {(r["id"], r["cue"]): r for r in load(source, "cases")}
            for probe in load(source, "probes"):
                key = probe["id"]
                view = probe["view"]
                if (
                    key not in runs
                    or probe["step"] != "4"
                    or probe["start"] != "0"
                    or view == "empty"
                ):
                    continue
                case = cases[key, probe["cue"]]
                complete = True
                for d, label in enumerate("yzw", 1):
                    mask = int(probe["at" + str(d)], 16)
                    correct, rival = evidence(mask, groups[key][d], int(case[label]))
                    if view == "clean":
                        check(
                            (correct, rival)
                            == (int(case["target" + str(d)]), int(case["rival" + str(d)])),
                            "mask",
                        )
                    hit = correct >= 4 and correct > rival
                    complete &= hit
                    counts[series, runs[key]["arm"], view, d].update(
                        n=1,
                        active_rival=int(rival > 0),
                        target_cells=correct,
                        max_rival_cells=rival,
                        empty=int(correct == rival == 0),
                        tie=int(correct == rival > 0),
                        wrong=int(correct < rival),
                        weak=int(rival < correct < 4),
                        hit=int(hit),
                    )
                check(complete == int(case[view]), "chain")
    rows = []
    for (series, arm, view, depth), vals in counts.items():
        check(
            sum(vals[k] for k in ("empty", "tie", "wrong", "weak", "hit")) == vals["n"] == 72,
            "denominator",
        )
        rows.append(dict(series=series, arm=arm, view=view, depth=depth, **vals))
    check(len(rows) == 2 * 9 * 3 * 3, "coverage")
    write(folder / "diagnosis.csv", rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    evaluate(p.parse_args().folder)
