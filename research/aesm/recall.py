"""Fresh STDP-only control panel with weight transfer and matched single-order exposure."""

import argparse
from itertools import product
from pathlib import Path

from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, interval
from neural_scaling.metrics import csv_write

from . import study
from .analysis import summarize

ARMS = ("fixed", "again", "frozen")


def design():
    records = []
    for seed, family, arm, restore in product(range(2101, 2113), range(181, 185), ARMS, (False, True)):
        s = study.spec("recall", 256, True, seed, family, arm)
        s.update(wiring=False, delay=False, restore=restore)
        s["id"] += "-cold" if restore else "-live"
        records.append(s)
    return records


def aggregate(rows):
    summaries = []
    reports = {}
    for arm in ARMS:
        subset = [r for r in rows if r["arm"] == arm]
        for metric in ("a", "b", "live", "cold", "joint"):
            grid = crossed(subset, lambda item, k=metric: item[k])
            reports[arm, metric] = grid
            value, lo, hi = interval(grid)
            summaries.append(
                {
                    "arm": arm,
                    "metric": metric,
                    "sum": int(grid.sum()),
                    "n": len(subset),
                    "value": value,
                    "lo95": lo,
                    "hi95": hi,
                }
            )
    contrasts = []
    decision = True
    for target, metric in product(("again", "frozen"), ("a", "b", "live", "cold", "joint")):
        v, lo, hi = interval(reports["fixed", metric] - reports[target, metric])
        contrasts.append({"control": target, "metric": metric, "difference": v, "lo95": lo, "hi95": hi})
        if metric == "joint":
            decision = decision and v >= 0.10 and lo > 0
    return summaries, contrasts, decision


def evaluate(folder, out):
    out.mkdir(exist_ok=True, parents=True)
    metadata = lab.load(folder / "manifest.json")
    if metadata["groups"]["recall"] != design() or lab.load(folder / "recall/failures.json"):
        raise ValueError("incomplete additional sessions")
    retained = {}
    runs, comparisons, ids = [], [], []
    for s in design():
        record = lab.load(folder / "recall" / (s["id"] + ".json.gz"))
        if record["spec"] != s:
            raise ValueError("corrupt specification")
        row, events, sets = summarize(record, None)
        live = [r for r in events if r["test"] == "train"]
        row["learning_sha"] = lab.digest(
            [e for e, t in zip(record["result"]["events"], record["tags"], strict=True) if t[2] == "train"]
        )
        if len(live) != 50:
            raise ValueError("missing learning frames")
        runs.append(row)
        ids.append(sets)
        key = {k: s[k] for k in ("seed", "family", "arm")}
        tag = tuple(key.values())
        if not s["restore"]:
            retained[tag] = (row, sets)
            continue
        earlier, source = retained.pop(tag)
        for k in ("initial_sha", "end_sha", "learning_sha", "stimulus_sha"):
            if earlier[k] != row[k]:
                raise ValueError("an isolated probe changed the learning process")
        a, b = [(int(source[k], 16) & int(sets[k], 16)).bit_count() for k in ("robust_a", "robust_b")]
        comparisons.append(
            {
                **key,
                "a": a,
                "b": b,
                "live": earlier["robust_joint"],
                "cold": row["robust_joint"],
                "joint": int(a > 0 and b > 0),
            }
        )
    summary, effects, decision = aggregate(comparisons)
    for name, data in (
        ("recall_runs.csv.gz", runs),
        ("recall_identities.csv.gz", ids),
        ("recall_pairs.csv", comparisons),
        ("recall_summary.csv", summary),
        ("recall_effects.csv", effects),
    ):
        csv_write(out / name, data)
    lab.save(out / "recall_gate.json", {"passed": decision})
    lab.save(out / "recall_manifest.json.gz", metadata)
    print("gate", decision)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--binary", type=Path, default=study.BINARY)
    p.add_argument("--evaluate-only", action="store_true")
    args = p.parse_args()
    lab.BIN = args.binary.resolve()
    if not args.evaluate_only:
        study.stage(args.folder, {"recall": design()}, args.workers)
    evaluate(args.folder, args.out)
