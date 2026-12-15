"""Audit the archived tables without a simulator. Classify first losses post hoc."""

import argparse
import csv
import gzip
from collections import Counter, defaultdict
from pathlib import Path

from neural_scaling import runner as lab
from temporal_access.study import checksum

from .analysis import check
from .study import HERE


def read(folder, name):
    path = folder / name
    with gzip.open(path, "rt") if name.endswith(".gz") else path.open() as f:
        return list(csv.DictReader(f))


def ids(row):
    return tuple(row[k] for k in ("series", "seed", "family", "arm"))


def inspect(folder, prefix=""):
    probes = defaultdict(list)
    for row in read(folder, prefix + "probes.csv.gz"):
        scores = [int(row[x]) for x in ("x_plus", "x_minus", "y_plus", "y_minus")]
        target = scores.pop(int(row["direction"]))
        best = max(scores)
        if row["fired"] == "0":
            result = "silent"
        elif target < 4:
            result = "below"
        elif target < best:
            result = "competitor"
        elif target == best:
            result = "tie"
        else:
            result = "hit"
        check(int(row["strict"]) == int(result == "hit"), "strict endpoint")
        probes[ids(row), row["motor"], row["path"], int(row["us"])].append(result)
    totals = defaultdict(Counter)
    first_losses = defaultdict(Counter)
    for row in read(folder, prefix + "actions.csv"):
        key = ids(row)
        motor = row["motor"]
        series, _, _, arm = key
        schedule = [0, 320000, 640000] if arm == "brief" else [0, 1280000]
        schedule.extend([2560000, 3840000, 5120000])

        def probe(t, path="intact", key=key, motor=motor):
            rows = probes[key, motor, path, t]
            check(len(rows) == 3, "probe count")
            return rows

        hist = "".join(str(int(probe(t).count("hit") >= 2)) for t in schedule)
        check(hist == row["history"], "incorrect acquisition history")
        totals[key]["final"] += int(hist[-1])
        for path in ("cut", "sham"):
            end = int(probe(schedule[-1], path).count("hit") >= 2)
            check(end == int(row[path]), "intervention mismatch")
            totals[key][path] += end
        if arm == "brief":
            check(not row["retained"], "short schedule used as long")
            continue
        axis = int(row["direction"]) // 2
        t = axis + 1
        new = hist[:t] == "0" * t and hist[t] == "1"
        retained = new and "0" not in hist[t:]
        check(int(retained) == int(row["retained"]), "retention mismatch")
        totals[key][("new_a", "new_b")[axis]] += int(retained)
        if arm == "loop" and new:
            tally = first_losses[series]
            tally["acquired"] += 1
            if retained:
                tally["retained"] += 1
                continue
            lost = hist.index("0", t)
            cases = probe(schedule[lost])
            tally[f"phase_{lost}"] += 1
            tally["lost"] += 1
            tally["fewer_than_two_motor_spikes"] += int(cases.count("silent") >= 2)
            tally.update(cases)
            tally["later_recovery"] += int("1" in hist[lost + 1 :])
    sessions = read(folder, prefix + "sessions.csv.gz")
    check(len(sessions) == len(totals) == (72 if prefix else 432), "session count")
    for row in sessions:
        score = totals[ids(row)]
        if row["arm"] != "brief":
            score["joint"] = int(score["new_a"] >= 1 and score["new_b"] >= 1)
            score["all_four"] = int(score["new_a"] + score["new_b"] == 4)
        check(all(int(row[k]) == v for k, v in score.items()), "session mismatch")
    for series, counter in first_losses.items():
        print("first losses", series, dict(sorted(counter.items())))


def compare(saved, rerun, raw):
    for path in sorted(saved.glob("*.csv*")):
        if path.name.endswith("costs.csv"):
            continue
        a, b = read(saved, path.name), read(rerun, path.name)
        check(a == b, f"data mismatch {path.name}")
    for path in sorted(saved.glob("*.json.gz")):
        if path.name == "replay.json.gz":
            continue
        a, b = lab.load(path), lab.load(rerun / path.name)
        check(a["jobs"] == b["jobs"], f"job mismatch {path.name}")
    pilot = lab.load(raw / "pilot/84000-8400-loop.json.gz")
    check(pilot["output_sha"] == lab.digest(pilot["result"]), "pilot hash")
    if (saved / "replay.json.gz").exists():
        check(
            pilot["output_sha"] == lab.load(saved / "replay.json.gz")["pilot_output_sha"],
            "pilot mismatch",
        )
    print("432 primary + 72 exploratory outputs and deterministic tables match")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rerun", type=Path)
    parser.add_argument("--raw", type=Path)
    args = parser.parse_args()
    saved = HERE / "results"
    inspect(saved)
    inspect(saved, "budget-")
    if args.rerun:
        if not args.raw:
            parser.error("--raw required with --rerun")
        compare(saved, args.rerun, args.raw)
        manifest = lab.load(args.raw / "pilot/manifest.json.gz")
        manifest.pop("jobs")
        manifest.pop("series")
        manifest.pop("budget")
        pilot = lab.load(args.raw / "pilot/84000-8400-loop.json.gz")
        manifest["pilot_output_sha"] = pilot["output_sha"]
        manifest["pilot_job"] = pilot["job"]
        manifest["analysis"] = {p.name: checksum(p) for p in HERE.glob("*.py")}
        manifest["checked_output_hashes"] = 504
        lab.save(args.rerun / "replay.json.gz", manifest)


if __name__ == "__main__":
    main()
