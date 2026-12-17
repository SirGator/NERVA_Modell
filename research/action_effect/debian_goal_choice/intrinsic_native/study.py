"""Measure label-neutral native motor output before any VM or learning."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby, product
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory, TemporaryFile

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
BINARY = LAB / "target/release/nerva-debian-intrinsic-motor"
OUT = HERE / "results"
SEEDS = range(93601, 93607)
ARMS = ("intrinsic", "drive_off", "labels_reversed")
HORIZON = 128
META = {
    "op": "init", "cells": 16, "contacts": 0, "horizon": HORIZON,
    "window_us": 64_000, "quorum": 6, "min_lead_us": 390,
}
INVERT = {"a": "b", "b": "a", "wait": "wait"}


def binding(seed, arm):
    order = Random(seed ^ 0xD39C105A).sample(range(16), 16)
    groups = {"a": sorted(order[:8]), "b": sorted(order[8:])}
    return {key: groups[INVERT[key]] for key in "ab"} if arm == "labels_reversed" else groups


def reconstruct(result, groups):
    def quorum(ports):
        seen = set()
        for time, port in result["spikes"]:
            if port in ports:
                seen.add(port)
            if len(seen) == META["quorum"]:
                return time
        return None

    times = {key: quorum(ids) for key, ids in groups.items()}
    ranked = sorted((t, key) for key, t in times.items() if t is not None)
    if not ranked:
        outcome = ("wait", "insufficient")
    elif len(ranked) == 2 and ranked[1][0] - ranked[0][0] < META["min_lead_us"]:
        outcome = ("wait", "ambiguous")
    else:
        outcome = (ranked[0][1], "quorum")
    return times, outcome


def measure(case):
    seed, arm = case
    groups = binding(seed, arm)
    with TemporaryFile() as logs, Popen([BINARY], stdin=PIPE, stdout=PIPE, stderr=logs) as host:
        init = exchange(host, {"op": "init", "seed": seed, "drive": arm != "drive_off", "motor_groups": groups})
        require(init == META, "Unexpected native graph configuration")
        decisions = [exchange(host, {"op": "step"}) for _ in range(HORIZON)]
        require(exchange(host, {"op": "step"})["op"] == "error", "Host exceeded its fixed horizon")
        host.stdin.close()
        require(host.wait(timeout=10) == 0, "Native motor process did not exit")
    return {"seed": seed, "arm": arm, "groups": groups, "init": init, "windows": decisions}


def longest(values):
    return max((sum(1 for _ in sequence) for _, sequence in groupby(values)), default=0)


def analyze(records):
    require(
        [(r["seed"], r["arm"]) for r in records] == list(product(SEEDS, ARMS)),
        "Incomplete exposure table",
    )
    summaries = []
    for r in records:
        seed, arm, groups, windows = r["seed"], r["arm"], r["groups"], r["windows"]
        require(groups == binding(seed, arm), "Motor ports did not match their fixed binding")
        require(r["init"] == META and len(windows) == HORIZON, "Horizon or graph changed")
        for index, row in enumerate(windows, 1):
            require(row["op"] == "step" and row["opportunity"] == index, "Missing motor opportunity")
            require(
                row["spikes"] == sorted(row["spikes"])
                and all(0 <= t <= META["window_us"] and 0 <= p < META["cells"] for t, p in row["spikes"]),
                "Spike fell outside the native motor window",
            )
            times, outcome = reconstruct(row, groups)
            require(
                times == row["quorum_us"] and outcome == (row["action"], row["reason"]),
                "Choice differs from actual motor spikes",
            )
        actions = Counter(x["action"] for x in windows)
        reasons = Counter(x["reason"] for x in windows)
        summary = {
            "seed": seed, "arm": arm, "opportunities": HORIZON,
            "a": actions["a"], "b": actions["b"], "wait": actions["wait"],
            "ambiguous": reasons["ambiguous"], "insufficient": reasons["insufficient"],
            "dual_quorum": sum(all(t is not None for t in x["quorum_us"].values()) for x in windows),
            "spikes": sum(len(x["spikes"]) for x in windows),
            "min_action": min(actions["a"], actions["b"]),
            "absolute_imbalance": abs(actions["a"] - actions["b"]),
            "longest_key_run": longest(x["action"] for x in windows if x["action"] != "wait"),
        }
        summaries.append(summary)

    results = {(r["seed"], r["arm"]): r for r in records}
    flips = 0
    for seed in SEEDS:
        native = results[seed, "intrinsic"]["windows"]
        renamed = results[seed, "labels_reversed"]["windows"]
        matches = [
            a["spikes"] == b["spikes"]
            and a["action"] == INVERT[b["action"]]
            and a["reason"] == b["reason"]
            and all(a["quorum_us"][key] == b["quorum_us"][INVERT[key]] for key in "ab")
            for a, b in zip(native, renamed, strict=True)
        ]
        flips += sum(matches)
    off = [r for r in summaries if r["arm"] == "drive_off"]
    natural = [r for r in summaries if r["arm"] == "intrinsic"]
    usable = sum(s["min_action"] >= 24 for s in natural)
    silent = sum(s["spikes"] == 0 and s["wait"] == HORIZON for s in off)
    decision = {
        "seeds": len(SEEDS), "opportunities_per_session": HORIZON,
        "enough_both_actions": usable, "drive_off_silent": silent,
        "label_flip_exact_windows": flips,
        "passed": usable >= 4 and silent == len(SEEDS) and flips == len(SEEDS) * HORIZON,
    }
    return summaries, decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    command = parser.parse_args().command
    raw = OUT / "observations.json.gz"
    if command == "run":
        require(not raw.exists(), "Use a fresh result destination")
        OUT.mkdir(exist_ok=True)
    else:
        saved = runner.load(raw)
        for name, fingerprint in saved["sources"].items():
            require(checksum(HERE / name) == fingerprint, f"Source changed {name}")
    if command == "verify":
        records = saved["records"]
    else:
        binary = checksum(BINARY)
        with ThreadPoolExecutor(max_workers=6) as pool:
            records = list(pool.map(measure, product(SEEDS, ARMS)))
        require(checksum(BINARY) == binary, "Native binary changed during measurement")
        if command == "replay":
            require(records == saved["records"], "Native motor re-execution differs")
    rows, decision = analyze(records)
    if command == "run":
        local = ("PLAN.md", "Cargo.toml", "Cargo.lock", "src/main.rs", "study.py")
        runner.save(raw, {
            "binary": binary,
            "sources": {name: checksum(HERE / name) for name in local},
            "records": records,
        })
        runner.save(OUT / "decision.json", decision)
        write(OUT / "sessions.csv", rows)
    else:
        require(decision == runner.load(OUT / "decision.json"), "Feasibility decision changed")
        with TemporaryDirectory() as work:
            fresh = Path(work) / "sessions.csv"
            write(fresh, rows)
            require(fresh.read_bytes() == (OUT / "sessions.csv").read_bytes(), "Session summary changed")
    print(len(records), "native motor sessions", decision)


if __name__ == "__main__":
    main()
