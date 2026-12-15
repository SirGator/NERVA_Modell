"""E09c. Fixed differential delays, unlabelled drive, external scoring by active output identity."""

import argparse
import random
from itertools import product
from pathlib import Path

import numpy as np

from neural_scaling import runner as lab
from neural_scaling.metrics import csv_write

from .study import HERE, checksum, manifest

ARMS = ("paired", "frozen", "no_drive", "late", "equal", "again")
COHORTS = {"confirm": range(1001, 1033), "repeat": range(1101, 1133)}
GAPS = (0, 500, 1000, 1500, 1900, 2000, 2100, 2500, 3000, 4000)
DIFFERENTIAL = [3000, 1000, 1000, 3000]
EQUAL = [2000] * 4
STAGES = ("pre", "early", "rest", "final", "quiet")


def cue(direction, gap=2000):
    return [[1000, direction, 1.6], [1000 + gap, 1 - direction, 1.6]]


def schedule(first, arm, rebuild=False):
    frames, tags = [], []

    def put(tag, pulses, probe=False):
        tags.append(tag)
        frames.append(
            {"pulses": pulses, "probe": probe, "learn": not probe and bool(pulses) and arm != "frozen"}
        )

    def panel(stage):
        for direction, gap in product(range(2), GAPS if stage == "quiet" else (2000,)):
            put((stage, direction, gap), cue(direction, gap), True)
        if stage == "quiet":
            for j in (0, 1, 2):
                put(("single", j, -1), [[1000, j, 1.6]] if j < 2 else [], True)

    if not rebuild:
        panel("pre")
        for block, direction in enumerate((first, first if arm == "again" else 1 - first)):
            drive = 12200 if arm == "late" else 4200
            pulses = cue(direction) + ([[drive, j, 0.2] for j in (2, 3)] if arm != "no_drive" else [])
            for k in range(16):
                put(("train", block, k), pulses)
            panel("early" if block == 0 else "final")
            for k in range(2 if block == 0 else 8):
                put(("pause", block, k), [])
            if not block:
                panel("rest")
    panel("quiet")
    return frames, tags


def initial(seed):
    rng = random.Random(seed)
    return [rng.uniform(0.455, 0.485) for _ in range(4)]


def session(destination, key, weights, delays, frames, tags):
    request = {"weights": weights, "delays": delays, "frames": frames}
    outputs, cost = lab.execute(request)
    lab.save(
        destination / (key + ".json.gz"),
        {"request": request, "tags": tags, "output": outputs, "cost": cost},
    )
    if not outputs:
        raise RuntimeError((key, cost))
    observations = {}
    t = 0
    before = None
    for frame, tag, output in zip(frames, tags, outputs, strict=True):
        if output["at"] != t or (frame["probe"] and before and output["weights"] != before):
            raise ValueError("state drift")
        t += 32000 * int(not frame["probe"])
        before = output["weights"]
        actual = sorted((time, cell) for time, cell in output["spikes"] if cell < 2)
        expected = sorted((time, cell) for time, cell, _ in frame["pulses"] if cell < 2)
        if actual != expected:
            raise ValueError("incorrect input spikes")
        observations[tag] = {j for time, j in output["spikes"] if j >= 2}
    return (
        observations,
        outputs[-1]["weights"],
        {"id": key, "request_sha": lab.digest(request), "output_sha": lab.digest(outputs), **cost},
    )


def success(hits, first):
    a, b = first, 1 - first

    def silent(stage, direction):
        return not hits[stage, direction, 2000]

    def learned(stage, direction):
        return hits[stage, direction, 2000] == {2 + direction}

    pre = all(silent("pre", x) for x in (a, b))
    acquisition = pre and learned("early", a)
    hold = acquisition and all(learned(stage, a) for stage in ("rest", "final", "quiet"))
    specific = silent("early", b) and silent("rest", b)
    new_b = pre and specific and learned("final", b) and learned("quiet", b)
    isolated = all(not hits["single", j, -1] for j in range(3))
    return {
        "pre_silent": int(pre),
        "new_a": int(acquisition),
        "specific": int(specific),
        "held": int(hold),
        "new_b": int(new_b),
        "isolated": int(isolated),
        "both": int(hold and new_b and isolated),
    }


def gap_pass(hits, gap):
    return all(hits["quiet", d, gap] == {2 + d} for d in (0, 1))


def run_seed(folder, cohort, seed, first, arm):
    key = f"{arm}-{seed}-{first}"
    weights = initial(seed)
    hits, trained, run = session(
        folder, key, weights, EQUAL if arm == "equal" else DIFFERENTIAL, *schedule(first, arm)
    )
    records = [run]
    row = {"cohort": cohort, "seed": seed, "first": first, "arm": arm, **success(hits, first)}
    for g in GAPS:
        if g:
            row[f"gap_{g}"] = int(gap_pass(hits, g))
    row["sync"] = int(bool(hits["quiet", 0, 0]))
    for j, w in enumerate(trained):
        row[f"start_{j}"] = weights[j]
        row[f"end_{j}"] = w
    for k, d in (("restore", DIFFERENTIAL), ("flatten", EQUAL)):
        row[k] = None
        if arm == "paired":
            replay, _, run = session(folder, f"{k}-{seed}-{first}", trained, d, *schedule(first, arm, True))
            records.append(run)
            row[k] = int(gap_pass(replay, 2000))
    return row, records


def interval(matrix):
    samples = np.random.default_rng(7503).integers(len(matrix), size=(4000, len(matrix)))
    values = matrix[samples].mean(axis=(1, 2))
    lo, hi = np.quantile(values, [0.025, 0.975])
    return {"rate": float(matrix.mean()), "lo95": float(lo), "hi95": float(hi)}


def analyze(rows):
    summary, effects, gates = [], [], {}
    for cohort, seeds in COHORTS.items():

        def grid(arm, key, cohort=cohort, seeds=seeds):
            by_seed = {
                (r["seed"], r["first"]): r[key] for r in rows if r["cohort"] == cohort and r["arm"] == arm
            }
            return np.array([[by_seed[s, i] for i in (0, 1)] for s in seeds])

        primary = grid("paired", "both")
        passed = primary.mean() >= 0.75
        for arm in ARMS:
            keys = [
                "pre_silent",
                "new_a",
                "specific",
                "held",
                "new_b",
                "isolated",
                "both",
                "sync",
                *(f"gap_{g}" for g in GAPS if g),
            ]
            if arm == "paired":
                keys.extend(("restore", "flatten"))
            for k in keys:
                matrix = grid(arm, k)
                summary.append(
                    {
                        "cohort": cohort,
                        "arm": arm,
                        "metric": k,
                        "count": int(matrix.sum()),
                        "den": matrix.size,
                        **interval(matrix),
                    }
                )
            if arm != "paired":
                delta = interval(primary - grid(arm, "both"))
                effects.append({"cohort": cohort, "arm": arm, **delta})
                passed = passed and delta["rate"] >= 0.25 and delta["lo95"] > 0
        gates[cohort] = {
            "criterion": bool(passed),
            "restored": int(grid("paired", "restore").sum()),
            "flat": int(grid("paired", "flatten").sum()),
        }
    return summary, effects, gates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.folder.mkdir(exist_ok=False, parents=True)
    args.out.mkdir(exist_ok=True, parents=True)
    lab.BIN = lab.LAB / "target/release/examples/temporal_pairing"
    specs = [(c, s, f, a) for c, seeds in COHORTS.items() for s, f, a in product(seeds, (0, 1), ARMS)]
    meta = manifest(1, specs, lab.LAB)
    meta["build"] = "cargo build --offline --locked --release --example temporal_pairing"
    meta["steps"] = {"frame_us": 32000, "training": 16, "pauses": [2, 8], "primary_gap_us": 2000}
    files = [
        lab.LAB / "examples/temporal_pairing.rs",
        HERE / "pairing.py",
        HERE / "PAIRING.md",
        lab.LAB / "../.." / "NERVA/src/framework/mod.rs",
    ]
    meta["study"] = {p.name: checksum(p) for p in files}
    lab.save(args.folder / "manifest.json", meta)
    rows, records = [], []
    for spec in specs:
        row, runs = run_seed(args.folder, *spec)
        rows.append(row)
        records.extend(runs)
    if checksum(lab.BIN) != meta["binary"]:
        raise RuntimeError("binary changed during series")
    summary, effects, gates = analyze(rows)
    print(gates)
    for name, data in (
        ("pairing.csv", summary),
        ("pairing_effects.csv", effects),
        ("pairing_trials.csv.gz", rows),
        ("pairing_runs.csv.gz", records),
    ):
        csv_write(args.out / name, data)
    lab.save(args.out / "pairing_manifest.json.gz", meta)
    lab.save(args.out / "pairing_gates.json", gates)


if __name__ == "__main__":
    main()
