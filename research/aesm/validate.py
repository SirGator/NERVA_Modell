"""Recompute AESM summaries and check native event hashes independently of timing costs."""

import argparse
import csv
import gzip
from collections import Counter
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory

from neural_scaling import runner as lab
from neural_scaling.metrics import read

from . import analysis, recall, study

BASE = study.HERE / "results"


def check(test, label):
    if not test:
        raise ValueError(label)


def number(value):
    if value == "":
        return None
    if value in ("True", "False"):
        return value == "True"
    try:
        return int(value)
    except ValueError:
        try:
            return float(value)
        except ValueError:
            return value


def typed(path):
    return [{k: number(v) for k, v in row.items()} for row in read(path)]


def compare(rows, path, skip=()):
    for reference, row in zip(read(path), rows, strict=True):
        check(row.keys() == reference.keys(), f"columns {path}")
        for k, value in row.items():
            if k not in skip:
                check(reference[k] == ("" if value is None else str(value)), f"mismatch {path} {k}")


def verify_windows(root, rows):
    ids = read(root / "identities.csv.gz")
    with gzip.open(root / "windows.csv.gz", "rt") as source:
        windows = groupby(csv.DictReader(source), key=lambda row: row["id"])
        for r, case, (key, group) in zip(rows, ids, windows, strict=True):
            check(key == r["id"] == case["id"], "misaligned window group")
            hits = {}
            time = 0
            totals = Counter()
            for row, tag in zip(group, study.schedule(r)[1], strict=True):
                stage, index, test = tag
                check(
                    (row["stage"], int(row["index"]), row["test"]) == tag and int(row["at"]) == time,
                    "clock",
                )
                check(int(row["demand"]) == int(row["spent"]) + int(row["shortage"]), "cost identity")
                if r["refill"] is not None:
                    check(
                        int(row["before"]) + int(row["supplied"])
                        == int(row["after"]) + int(row["spent"]) + int(row["discarded"]),
                        "budget identity",
                    )
                if test == "train":
                    time += 32000
                    totals.update({k: int(row[k]) for k in analysis.COST})
                else:
                    active = int(row["cells"], 16)
                    check(active.bit_count() == int(row["active"]), "active-cell count")
                    hits[stage, test, index] = {j for j in range(active.bit_length()) if active & (1 << j)}
            counts, masks = analysis.acquisition(hits)
            check(time == r["sim_us"] and all(r[k] == n for k, n in totals.items()), "live counts")
            check(all(r[k] == v for k, v in counts.items()), "acquisition")
            check(all(case[k] == (v or "") for k, v in masks.items()), "identity")


def tables(root):
    rows = typed(root / "runs.csv.gz")
    expected = [s["id"] for c in study.COHORTS for s in study.design(c)]
    check([r["id"] for r in rows] == expected, "design")
    check(study.checksum(study.BANK) == lab.load(root / "manifest.json.gz")["archive"], "Debian bank")
    verify_windows(root, rows)
    summary, intervals, effects, gates = analysis.contrasts(rows)
    compare(summary, root / "summary.csv")
    compare(intervals, root / "intervals.csv")
    compare(effects, root / "effects.csv")
    check(lab.load(root / "gates.json") == gates, "main gate")
    pairs = typed(root / "recall_pairs.csv")
    checks = typed(root / "recall_runs.csv.gz")
    names = read(root / "recall_identities.csv.gz")
    check([r["id"] for r in checks] == [s["id"] for s in recall.design()], "fresh design")
    for item, x, y, i, j in zip(pairs, checks[::2], checks[1::2], names[::2], names[1::2], strict=True):
        check(x["learning_sha"] == y["learning_sha"] and x["end_sha"] == y["end_sha"], "unmatched transfer")
        check(x["id"] == i["id"] and y["id"] == j["id"], "recall identities")
        for d in ("a", "b"):
            k = "robust_" + d
            check(item[d] == (int(i[k], 16) & int(j[k], 16)).bit_count(), "persistent neuronal identity")
        check(item["joint"] == int(bool(item["a"] and item["b"])), "joint decision")
    summary, effects, decision = recall.aggregate(pairs)
    compare(summary, root / "recall_summary.csv")
    compare(effects, root / "recall_effects.csv")
    check(lab.load(root / "recall_gate.json") == {"passed": decision}, "transfer gate")
    print("Validated both designs, raw denominators, masks, balances and intervals.")


def fingerprints(rows):
    return lab.digest([[r["id"], r["request_sha"], r["output_sha"]] for r in rows])


def replay(main, additional):
    report = {}
    for folder, label in ((main, ""), (additional, "recall_")):
        previous = lab.load(BASE / (label + "manifest.json.gz"))
        fresh = lab.load(folder / "manifest.json")
        selected = {c: study.stationary(specs) for c, specs in previous["groups"].items()}
        check(fresh["groups"] == selected, "unmatched stationary replay design")
        expected = {s["id"] for specs in selected.values() for s in specs}
        archive = read(BASE / (label + "runs.csv.gz"))
        archive = [r for r in archive if r["id"] in expected]
        check(len(archive) == len(expected), "missing stationary reference")
        observed = []
        for row in archive:
            record = lab.load(folder / row["cohort"] / (row["id"] + ".json.gz"))
            check(record["cost"].get("exit") == 0, "replay failed")
            check(all(row[k] == record[k] for k in ("request_sha", "output_sha")), row["id"])
            observed.append(
                {
                    "id": record["spec"]["id"],
                    "request_sha": record["request_sha"],
                    "output_sha": record["output_sha"],
                }
            )
        check(fingerprints(observed) == fingerprints(archive), "hash order")
        print(len(archive), "identical request and output hash pairs")
        report[label.rstrip("_") or "main"] = {
            "runs": len(archive),
            "original_binary": previous["binary"],
            "replay_binary": fresh["binary"],
            "sha256": fingerprints(archive),
            "changed_files": [
                k
                for k in sorted(fresh["source"].keys() | previous["source"].keys())
                if fresh["source"].get(k) != previous["source"].get(k)
            ],
        }
    return report


def smoke():
    bank = lab.load(study.BANK)
    lab.BIN = study.BINARY
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for group in (*study.COHORTS, "recall"):
            defs = recall.design() if group == "recall" else study.design(group)
            runs = read(BASE / ("recall_runs.csv.gz" if group == "recall" else "runs.csv.gz"))
            by_id = {r["id"]: r for r in runs}
            defs = study.stationary(defs)
            for s in (defs[0], defs[-1]):
                cost = study.run(folder, s, bank)
                check(cost.get("exit") == 0, "smoke run")
                record = lab.load(folder / (s["id"] + ".json.gz"))
                check(all(by_id[s["id"]][k] == record[k] for k in ("request_sha", "output_sha")), s["id"])
    print("10 native sample replays matched.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, nargs=2, metavar=("MAIN", "RECALL"))
    parser.add_argument("--report", type=Path)
    opt = parser.parse_args()
    tables(BASE)
    if opt.replay:
        report = replay(*opt.replay)
        if opt.report:
            lab.save(opt.report, report)
    else:
        smoke()
