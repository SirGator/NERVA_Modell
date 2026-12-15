"""Integrity checks shared by the abbreviated and full CPU reproductions."""

import argparse
import csv
import gzip
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from .fit_models import crossed, interval
from .metrics import read
from .replay import MACHINE, SERIES
from .run_screening import matching
from .runner import ROOT, digest, load


def require(ok, what):
    if not ok:
        raise ValueError(what)


def reference(directory):
    for line in (ROOT / "manifests/reference.sha256").read_text().splitlines():
        checksum, path = line.split()
        require(sha256((directory / path).read_bytes()).hexdigest() == checksum, path)


def identity(r):
    return r["series"], r["id"]


def check_tables(results, records, specs):
    scores = {identity(r): r for r in read(results / "scores.csv.gz")}
    require(set(scores) == {k for k in specs if k[0] in SERIES[2:]}, "missing run")
    counts = defaultdict(Counter)
    with gzip.open(results / "trials.csv.gz", "rt") as file:
        for t in csv.DictReader(file):
            if t["stage"] == "post" and int(t["view"]) >= 2:
                c = counts[identity(t)]
                for k in ("bin4", "bin1", "silent", "saturated", "A", "output_spikes"):
                    c[k] += int(t[k])
                c["queries"] += 1
                require(int(t["bin4"]) == int(t["choice"] == t["key"]), "non-strict classification")
                require((int(t["choice"]) == -2) == bool(int(t["silent"])), "silent decision")
    require(set(counts) == set(scores), "incomplete trial set")
    summary = read(results / "summary.csv")
    totals = defaultdict(Counter)
    groups = defaultdict(list)
    for k, r in scores.items():
        spec = specs[k]
        cfg = records[k]["config"]
        require(counts[k]["queries"] == 18 and all(int(r[x]) == y for x, y in counts[k].items()), k)
        require(
            int(r["actual"]) == int(r["n"]) + int(r["grown"])
            and int(r["s"]) == int(r["n"]) * int(r["degree"]),
            "graph census",
        )
        require(r["output_sha"] == records[k]["sha"] and float(r["drive"]) == cfg["drive"], k)
        require(
            spec["group"] == r["group"]
            and int(r["seed"]) == spec["seed"]
            and int(r["family"]) == spec["family"],
            k,
        )
        require(int(r["s"]) + int(r["grown"]) * int(r["degree"]) - int(r["cut"]) == int(r["final_s"]), k)
        g = k[0], r["group"]
        groups[g].append(r)
        totals[g].update(counts[k])
    require(len(summary) == len(groups), "incomplete group table")
    for r in summary:
        g = r["stage"], r["group"]
        require(all(int(r[x]) == y for x, y in totals[g].items()), g)
        require(bool(r["retention"]) == bool(int(r["early_A"])), g)
        if r["stage"] in ("confirm", "replicate") and r["group"] == "time":
            actual = interval(crossed(groups[g], lambda z: (int(z["bin4"]) - int(z["bin1"])) / 18))
            require(actual == [float(r[k]) for k in ("benefit", "tlo", "thi")], "incorrect paired interval")
    require(
        digest(matching([r for (stage, _), r in scores.items() if stage == "calibration"]))
        == digest(load(results / "matching.json")),
        "matching changed",
    )
    memory = defaultdict(set)
    for r in read(results / "memory.csv.gz"):
        if r["hit"] == "1":
            memory[identity(r), r["phase"]].add(int(r["item"]))
    for k, r in scores.items():
        earned = memory[k, "early"] & {0, 1}
        require(
            int(r["early_A"]) == len(earned) and int(r["retained"]) == len(earned & memory[k, "final"]), k
        )
    for r in load(results / "regional.json.gz"):
        k = identity(r)
        for stage, n, s in (("before", "n", "s"), ("after", "actual", "final_s")):
            require(
                abs(sum(r[stage]["mass"]) - int(scores[k][n])) < 1e-6
                and abs(sum(map(sum, r[stage]["flow"])) - int(scores[k][s])) < 1e-5,
                k,
            )
    for stage, tags in [("debian", ("down", "matched")), ("regions", ("active", "random", "fixed"))]:
        for r in groups[stage, tags[0]]:
            keys = [(stage, f"{tag}-{r['seed']}-{r['family']}") for tag in tags]
            require(
                len({records[k]["audit"][1]["state"] for k in keys}) == 1,
                "different pre-intervention states",
            )
            for field in ("actual", "final_s", "cut", "inhibitory", "delay_us"):
                require(len({scores[k][field] for k in keys}) == 1, f"unmatched intervention {field}")
    expected = load(ROOT / "prereg/forecasts.json")
    require(digest(expected) == load(results / "fits.json")["forecast_digest"], "forecast changed")
    p = read(results / "predictions.csv")
    for r in p:
        value = expected["models"]["bin4"]["predictions"][r["group"]]
        g = totals[r["series"], r["group"]]
        require(
            float(r["predicted"]) == value and abs(float(r["observed"]) - g["bin4"] / g["queries"]) < 1e-12,
            "unlocked estimate",
        )
    print(
        len(scores),
        "runs,",
        sum(t["queries"] for t in counts.values()),
        "decisions,",
        len(summary),
        "conditions",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    if args.reference:
        reference(args.reference)
    bank = load(ROOT / "results/bank.json.gz")
    bundle = load(ROOT / "manifests/runs.json.gz")
    records = {identity(r): r for r in load(ROOT / "manifests/audit.json.gz")}
    audit = load(ROOT / "manifests/replay.json.gz")
    specs = {}
    for name in SERIES:
        item = bundle[name]
        require(item["manifest"]["bank_sha"] == digest(bank if name in MACHINE else None), name)
        require(audit[name]["sha"] == digest(item["expected"]), name)
        for spec in item["manifest"]["specs"]:
            key = name, spec["id"]
            specs[key] = spec
            require(records[key]["sha"] == item["expected"][key[1]]["output_sha"], key)
            if args.replay:
                trial = load(args.replay / name / (key[1] + ".json.gz"))
                require(
                    trial["audit"] == records[key]["audit"] and trial["config"] == records[key]["config"],
                    key,
                )
    require(set(specs) == set(records), "incomplete audit")
    check_tables(ROOT / "results", records, specs)


if __name__ == "__main__":
    main()
