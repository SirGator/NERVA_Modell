#!/usr/bin/env python3
"""Replay physically captured retinal impulses; keep all scores outside NERVA."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DATA_SHA = "4b98dff97e3b4de42ab7beecfb1d10fc5e019040f301919c62eec0625b3b9263"
SEEDS = (94091, 94092, 94093)
GROUPS = {"boundary": [4, 5, 9, 10], "center": [2, 7], "intermediate": [3, 6, 8, 11], "wait": [1, 12]}
MOTORS = {"LEFT_ARROW": 0, "RIGHT_ARROW": 1}
EXPECTED_GEOGRAPHY = {4: -2, 5: -2, 9: 2, 10: 2}
SWAP = {4: 9, 5: 9, 9: 4, 10: 4}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixture(path):
    if sha(path) != DATA_SHA:
        raise ValueError("unexpected physical capture corpus")
    with gzip.open(path, "rt") as source:
        corpus = json.load(source)
    raw = corpus["stimuli"]
    first, duplicate = (session["rows"] for session in corpus["sessions"])
    assert [row["step"] for row in first] == list(range(1, 13))
    assert len(duplicate) == len(first)
    stimuli, expected = {}, {}
    for row, repeat, reference in zip(first, duplicate, corpus["trials"]["intact"]):
        step = row["step"]
        assert (repeat["before_pose"], repeat["after_pose"]) == (row["before_pose"], row["after_pose"])
        assert [raw[row[k]] for k in ("before", "after")] == [raw[repeat[k]] for k in ("before", "after")]
        assert row["event"] == repeat["event"]
        motor = MOTORS[row["event"]["event"]] if row["event"] else None
        stimuli[step] = {"before": raw[row["before"]], "after": raw[row["after"]], "motor": motor}
        delta = row["after_pose"] - row["before_pose"]
        target = [int(delta < 0)] if delta else []
        counts = Counter(int(event["dx"] > 0) for event in reference["evidence"])
        expected[step] = {"side": target, "motion": [counts[0], counts[1]], "motor": motor}
        if step in EXPECTED_GEOGRAPHY:
            assert row["before_pose"] == EXPECTED_GEOGRAPHY[step] and motor is not None
    assert stimuli[4]["before"] == stimuli[5]["before"]
    assert stimuli[9]["before"] == stimuli[10]["before"]
    west, east = [set(address for _, address in stimuli[step]["before"]) for step in (4, 9)]
    assert (len(west & east), len(west - east), len(east - west)) == (1041, 108, 97)
    return stimuli, expected, west, east


def order(seed):
    rng = random.Random(seed)
    windows = []
    for _ in range(8):
        block = GROUPS["boundary"].copy()
        rng.shuffle(block)
        windows.extend(block)
    return windows


def evaluate(executable, job):
    return json.loads(subprocess.run(
        [str(executable)], input=json.dumps(job, separators=(",", ":")),
        stdout=subprocess.PIPE, text=True, check=True,
    ).stdout)


def sides(trace, field="early"):
    return [side for _, side in trace[field]]


def probe_conditions(stimuli):
    probes = {(step, "intact"): row for step, row in stimuli.items()}
    for step in GROUPS["boundary"]:
        row = stimuli[step]
        probes[step, "tonic_swap"] = {**row, "tonic": stimuli[SWAP[step]]["before"]}
        probes[step, "tonic_cut"] = {**row, "tonic": []}
        probes[step, "feedback_withheld"] = {**row, "after": []}
    return probes


def update_audit(record, west, east):
    current = {}
    common = west & east
    epochs = []
    for n, trace in enumerate(record, 1):
        for pair, side, value in trace["closure_deviations"]:
            current[tuple(divmod(pair, 3840)) + (side,)] = value
        sums = [[sum(current.get((port, carrier, side), 0) for carrier in common)
                 for side in range(2)] for port in range(2)]
        excursions = [[sum(abs(current.get((port, carrier, side), 0)) for carrier in common)
                       for side in range(2)] for port in range(2)]
        epochs.append({"window": n, "common_signed_steps": sums, "common_abs_steps": excursions})
    masks = {"common": common, "west_exclusive": west-east, "east_exclusive": east-west}
    return {
        "trajectory": epochs,
        "final": {
            name: [[dict(sorted(Counter(
                current.get((port, carrier, side), 0) for carrier in carriers
            ).items())) for side in range(2)] for port in range(2)]
            for name, carriers in masks.items()
        },
    }


def score(record, probes, expected):
    measured = dict(zip(probes, record["probes"], strict=True))
    for (step, condition), trace in measured.items():
        direction = expected[step]
        witness = [] if condition == "feedback_withheld" else direction["side"]
        count = [0, 0] if condition == "feedback_withheld" else direction["motion"]
        if sides(trace, "delivered") != witness or trace["motion"] != count:
            raise ValueError(f"unmatched original optical motion: {step=} {condition=} {trace=}")
        if trace["closure_changes"] != 0:
            raise ValueError("learning was enabled during a diagnostic fork")
        motor = direction["motor"]
        assert trace["copies"] == ([[4000, 8*motor+i] for i in range(8)] if motor is not None else [])
        assert all(t == 4350 for t, _ in trace["early"])
    exact = {}
    for section, indices in GROUPS.items():
        exact[section] = sum(sides(measured[j, "intact"]) == expected[j]["side"] for j in indices)
    complete = exact["boundary"] == 4 and exact["wait"] == 2
    causal = complete
    for step in GROUPS["boundary"]:
        motor = expected[step]["motor"]
        inverse = [1-motor] if not expected[step]["side"] else []
        causal &= (
            sides(measured[step, "tonic_swap"]) == inverse
            and sides(measured[step, "tonic_cut"]) == []
            and sides(measured[step, "feedback_withheld"]) == sides(measured[step, "intact"])
        )
    return {"exact": exact, "endpoint_panel": complete, "causal_panel": causal}


def run(args):
    stimuli, expected, west, east = fixture(args.dataset)
    probes = probe_conditions(stimuli)
    starts = []
    for seed in SEEDS:
        acquisition = order(seed)
        arms = {}
        for label, learn in (("trained", True), ("frozen", False)):
            native = evaluate(args.native, {
                "seed": seed,
                "learning": learn,
                "training": [stimuli[step] for step in acquisition],
                "probes": list(probes.values()),
            })
            assert len(native["training"]) == len(acquisition)
            for step, trace in zip(acquisition, native["training"], strict=True):
                assert sides(trace, "delivered") == expected[step]["side"]
                assert trace["motion"] == expected[step]["motion"]
                assert trace["gates"] == len({address for _, address in stimuli[step]["before"]})
                assert learn or trace["closure_changes"] == 0
            arms[label] = {"score": score(native, probes, expected), **native,
                           "weights": update_audit(native["training"], west, east)}
        assert (arms["trained"]["cells"], arms["trained"]["contacts"]) == (
            arms["frozen"]["cells"], arms["frozen"]["contacts"])
        stock = evaluate(args.stock, {
            "learning": True,
            "linked": True,
            "training": [stimuli[step] for step in acquisition[:16]],
            "probes": list(stimuli.values()),
        })
        stock_score = {}
        for section, indices in GROUPS.items():
            stock_score[section] = sum(sides(stock["probes"][j-1]) == expected[j]["side"] for j in indices)
        starts.append({"seed": seed, "acquisition": acquisition, "arms": arms,
                       "action_only": {"score": stock_score, **stock}})
        print(f"{seed} trained {arms['trained']['score']}, frozen {arms['frozen']['score']}, stock {stock_score}",
              file=sys.stderr, flush=True)
    paired = Counter()
    for start in starts:
        for name, value in start["arms"].items():
            paired[name + "_endpoint"] += value["score"]["endpoint_panel"]
            paired[name + "_causal"] += value["score"]["causal_panel"]
    return {
        "physical_source": "63088d8bf8efe2021bb392deae34a6146b8924e9",
        "sha256_dataset": sha(args.dataset),
        "sha256_native": sha(args.native),
        "sha256_stock": sha(args.stock),
        "sources": {name: sha(HERE / name) for name in (
            "PLAN.md", "Cargo.toml", "Cargo.lock", "src/main.rs", "src/confirmation.rs",
            "study.py", "../copy_forecast/src/main.rs", "../native/src/graph.rs",
        )},
        "core": "6080dca17177925178b4e64656757a212420207e",
        "probe_order": list(probes),
        "expected": expected,
        "paired": dict(paired),
        "passed": (
            paired["trained_endpoint"] >= 2
            and paired["trained_endpoint"] - paired["frozen_endpoint"] >= 2
            and paired["trained_causal"] >= 2
        ),
        "starts": starts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--native", type=Path, default=HERE / "target/release/nerva-context-copy-forecast")
    parser.add_argument("--stock", type=Path, default=HERE / "target/release/nerva-copy-forecast")
    parser.add_argument("--output", type=Path, default=HERE / "results/study.json.gz")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.verify:
        parser.error("output already exists, use --verify or choose a new --output")
    result = run(args)
    payload = (json.dumps(result, separators=(",", ":"), sort_keys=True) + "\n").encode()
    if args.verify:
        with gzip.open(args.output, "rt") as source:
            original = json.load(source)
        for key in ("sha256_native", "sha256_stock"):
            if result.pop(key) != original.pop(key):
                print(f"{key} differs for the rebuilt executable.", file=sys.stderr)
        assert original == json.loads(json.dumps(result)), "exact study mismatch"
        print("Exact three-start physical replay verified.")
    else:
        with args.output.open("xb") as target:
            target.write(gzip.compress(payload, mtime=0))


if __name__ == "__main__":
    main()
