"""Exploratory bridge-gain diagnosis, with the original input and local dynamics."""

import argparse
import itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm0.host import execute
from ndm_choice.analysis import check
from neural_scaling import runner
from selectivity.tables import write
from temporal_access.study import checksum

from .analysis import CONTACTS, LAYOUTS, classify, readout, trial_valid
from .study import CAPTURES, FAMILIES, HERE, LAB, SEEDS, name

BIN = LAB / "target/release/examples/relay_bridge"
GRIDS = (1.0, 1.5, 1.95)
DESIGN = {"raster": FAMILIES[:3], "desktop": CAPTURES[:2]}


def select():
    for kind, families in DESIGN.items():
        yield from (
            (kind, family, seed)
            for family, seed in itertools.product(families, SEEDS[:3])
        )


def original(raw, pair):
    kind, family, seed = pair
    return runner.load(
        raw / (name(kind, {"family": family, "seed": seed}) + ".json.gz")
    )


def execute_one(raw, folder, pair):
    anchor = original(raw, pair)
    check(anchor["digest"] == runner.digest(anchor["result"]), "bad pulse evidence")
    d = anchor["result"]
    result, cost = execute(
        {
            "seed": anchor["job"]["seed"],
            "background": d["background"],
            "weak": d["weak_pulses"],
            "strong": d["strong_pulses"],
        },
        120,
        BIN,
    )
    f = folder / ("-".join(map(str, pair)) + ".json.gz")
    row = {
        "pair": pair,
        "source": anchor["digest"],
        "cost": cost,
        "arms": result,
        "sha": runner.digest(result),
    }
    runner.save(f, row)
    check(result is not None, "failed bridge job")
    print("bridge", *pair, "cpu_us", cost["cpu_us"], flush=True)


def validate(record, initial):
    check(
        record["source"] == initial["digest"]
        and record["sha"] == runner.digest(record["arms"]),
        "provenance",
    )
    arms = {(round(a["gain"], 2), a["layout"], a["weak"]): a for a in record["arms"]}
    check(
        set(arms) == set(itertools.product(GRIDS, LAYOUTS, (False, True)))
        and len(record["arms"]) == 12,
        "incomplete gain comparison",
    )
    first = {a["layout"]: a for a in initial["result"]["arms"] if a["adaptive"]}
    for (gain, layout, weak), arm in arms.items():
        baseline = next(
            c for c in first[layout]["conditions"] if c["crowded"] and c["weak"] == weak
        )
        if gain == 1.0:
            check(
                arm["blank"] == baseline["blank"]
                and arm["trials"] == baseline["trials"]
                and arm["budget"] == first[layout]["budget"],
                "reference not exactly reproduced",
            )
        index = "relay" if layout == "direct" else "direct"
        other = arms[gain, index, weak]["budget"]
        check(
            {k: v for k, v in arm["budget"].items() if k != "wiring_hash"}
            == {k: v for k, v in other.items() if k != "wiring_hash"},
            "unequal weight budget",
        )
        check(arm["budget"]["active_contacts"] == CONTACTS, "changed active contacts")
        for a, b in zip(arm["trials"], baseline["trials"], strict=True):
            trial_valid(a, b["spikes"][0], None)
        trial_valid(arm["blank"], baseline["blank"]["spikes"][0], None)
        check(len(arm["persistence"]) == len(arm["trials"]), "missing after-response")
    return arms


def measure(raw, folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda p: execute_one(raw, folder, p), select()))
    meta = {
        p.name: checksum(p)
        for p in (
            Path(__file__),
            HERE / "BRIDGE.md",
            HERE / "circuit.rs",
            LAB / "examples/relay_bridge.rs",
            BIN,
        )
    }
    runner.save(folder / "manifest.json.gz", meta)


def extract(raw, folder):
    rows = []
    for p in select():
        original_record = original(raw, p)
        f = folder / ("-".join(map(str, p)) + ".json.gz")
        data = runner.load(f)
        check(tuple(data["pair"]) == p, "assignment")
        arms = validate(data, original_record)
        for (gain, layout, weak), a in arms.items():
            n = len(a["trials"]) // 2
            outputs = list(readout(a["trials"][n:], a["trials"][:n], a["blank"], 2))
            check(len(outputs) == n, "missing outputs")
            rows.append(
                {
                    "kind": p[0],
                    "family": p[1],
                    "seed": p[2],
                    "gain": gain,
                    "layout": layout,
                    "weak": weak,
                    "trials": n,
                    "blank_spikes": len(a["blank"]["spikes"][2]),
                    "blank_last10ms": a["blank_persist"][1],
                    "samples": outputs,
                    "tail": a["persistence"][n:],
                    "sha": data["sha"],
                    "source": data["source"],
                    "active_contacts": a["budget"]["active_contacts"],
                    "cells": a["budget"]["cells"],
                }
            )
    return {"sources": runner.load(folder / "manifest.json.gz"), "rows": rows}


def summarize(data):
    src = data["sources"]
    for p in (
        Path(__file__),
        HERE / "BRIDGE.md",
        HERE / "circuit.rs",
        LAB / "examples/relay_bridge.rs",
    ):
        check(checksum(p) == src[p.name], "bridge source checksum")
    outcomes = []
    for kind, gain, layout, weak in itertools.product(
        DESIGN, GRIDS, LAYOUTS, (False, True)
    ):
        rows = [
            r
            for r in data["rows"]
            if (r["kind"], r["gain"], r["layout"], r["weak"])
            == (kind, gain, layout, weak)
        ]
        check(len(rows) == len(DESIGN[kind]) * 3, "design")
        p = [s for r in rows for s in r["samples"]]
        counts = [classify(x["scores"], x["scene"]) for x in p]
        times = [t for r in rows for t in r["tail"]]
        outcomes.append(
            {
                "kind": kind,
                "gain": gain,
                "layout": layout,
                "weak": weak,
                "trials": len(p),
                "strict": sum(c[0] for c in counts),
                "separated": sum(c[1] for c in counts),
                "silent": sum(x["spikes"] == 0 for x in p),
                "spikes_mean": sum(x["spikes"] for x in p) / len(p),
                "blank_spikes_mean": sum(r["blank_spikes"] for r in rows) / len(rows),
                "tails_last10ms": sum(t[1] > 0 for t in times),
                "blank_tails_last10ms": sum(r["blank_last10ms"] > 0 for r in rows),
            }
        )
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--measure", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    file = HERE / "results/bridge.json.gz"
    csv = HERE / "results/bridge.csv"
    if args.measure or args.replay:
        check(args.raw is not None, "supply the raw main campaign")
        folder = args.measure or args.replay
        measure(args.raw, folder)
        current = extract(args.raw, folder)
        if args.measure:
            check(not file.exists() and not csv.exists(), "existing bridge results")
            runner.save(file, current)
            write(csv, summarize(current))
        else:
            check(current == runner.load(file), "bridge replay changed")
    summary = summarize(runner.load(file))
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / csv.name
        write(path, summary)
        check(path.read_bytes() == csv.read_bytes(), "table differs")
    print("Validated", len(summary), "bridge comparisons")


if __name__ == "__main__":
    main()
