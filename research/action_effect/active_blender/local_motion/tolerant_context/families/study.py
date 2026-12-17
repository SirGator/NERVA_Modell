#!/usr/bin/env python3
"""Evaluate unchanged acquired forecasts in the independent light and mirror scenes."""

import argparse
from collections import Counter
import gzip
import importlib.util
import itertools
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("tolerant_study", HERE / "../study.py")
pilot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pilot)
prior = pilot.prior
FAMILY_SHA = "1b49c569d60396a25581cb9f76ec7be7c5befe28e3bc9626b9146c5218fd85ce"
PILOT_SHA = "1582138c5e75ae00539829d5f7466d9efb91cffb9b4642a115f46ec5ee6fa8cb"
SCENES = ("light", "mirror")
COMMAND = {"left": -1, "right": 1, "wait": 0}
MOTOR = {"left": 0, "right": 1, "wait": None}


def opportunities(path):
    if prior.sha(path) != FAMILY_SHA:
        raise ValueError("unexpected published light/mirror archive")
    with gzip.open(path, "rt") as source:
        corpus = json.load(source)
    raw = corpus["stimuli"]
    original = corpus["sessions"]
    evidence = iter(corpus["trials"]["intact"])
    assert Counter(lap["scene"] for lap in original) == {name: 2 for name in SCENES}
    receipts, labels, exposures = {}, {}, Counter()
    for lap in original:
        scene = lap["scene"]
        assert lap["error"] is None and lap["readonly"] == [True, True]
        begin = 0
        for index, row in enumerate(lap["rows"], 1):
            command = row["key"]
            assert row["step"] == index and row["before_pose"] == begin
            end = max(-2, min(2, begin + COMMAND[command]))
            expected = [] if end == begin else [int(end < begin)]
            target = {"event": command.upper() + "_ARROW", "pose": end} if command != "wait" else None
            assert row["event"] == target and row["after_pose"] == end
            assert row["reports"] == ([] if target is None else [[command], []])
            frame_pair = {"before": raw[row["before"]], "after": raw[row["after"]], "motor": MOTOR[command]}
            key = scene, begin, command
            assert frame_pair == receipts.setdefault(key, frame_pair)
            counts = Counter(int(event["dx"] > 0) for event in next(evidence)["evidence"])
            label = {"side": expected, "native_motion": [counts[0], counts[1]], "motor": MOTOR[command]}
            assert label == labels.setdefault(key, label)
            exposures[key] += 1
            begin = end
    assert next(evidence, None) is None
    assert sum(exposures.values()) == 80
    assert set(receipts) == set(itertools.product(SCENES, range(-2, 3), COMMAND))
    assert all(n == 2 for key, n in exposures.items() if key[-1] != "wait")
    return receipts, labels, exposures


def group(pose, command, expected):
    if command == "wait":
        return "wait"
    if abs(pose) < 2:
        return "interior_move"
    end = "west" if pose < 0 else "east"
    return end + ("_inward" if expected else "_blocked")


def summarize(labels, responses):
    output = {family: {} for family in SCENES}
    for (scene, pose, command, treatment), response in responses.items():
        key = scene, pose, command
        witness = labels[key]
        target = witness["side"]
        expected = group(pose, command, target)
        details = output[scene].setdefault(treatment, {}).setdefault(expected, Counter())
        forecast = pilot.sides(response)
        details.update(
            denominator=1,
            exact=forecast == target,
            wrong_sign=bool(target) and bool(forecast) and forecast != target,
            false_silence=bool(target) and not forecast,
            false_motion=not target and bool(forecast),
            witnessed=pilot.sides(response, "delivered") == target,
            veto_spiked=bool(response["veto"]),
        )
    return output


def assess(args):
    published, _, _, _ = prior.fixture(args.dataset)
    receipts, labels, exposures = opportunities(args.families)
    result = HERE / "../results/study.json.gz"
    if prior.sha(result) != PILOT_SHA:
        raise ValueError("the primary acquisition archive changed")
    with gzip.open(result, "rt") as source:
        acquisition = json.load(source)
    inputs = {(scene, i, cmd, arm): dict(row, veto_cut=arm == "prior_only")
              for (scene, i, cmd), row in receipts.items() for arm in ("intact", "prior_only")}
    budgets = set()
    starts = []
    for learned in acquisition["starts"]:
        seed = learned["seed"]
        order = learned["acquisition"]
        assert order == prior.order(seed)
        arms = {}
        for arm, (pooled, activated) in pilot.ARMS.items():
            raw = prior.evaluate(args.native, {
                "seed": seed, "pooled": pooled, "learning": activated,
                "training": [published[i] for i in order],
                "probes": list(inputs.values()),
            })
            reference = learned["arms"][arm]
            assert raw["training"] == reference["training"]
            assert raw["cells"] == reference["cells"] and raw["contacts"] == reference["contacts"]
            budgets.add((raw["cells"], raw["contacts"]))
            observations = dict(zip(inputs, raw["probes"], strict=True))
            for (scene, pose, command, treatment), trace in observations.items():
                target = labels[scene, pose, command]
                motor = target["motor"]
                expected_copies = [[4000, 8*motor+i] for i in range(8)] if motor is not None else []
                assert trace["copies"] == expected_copies
                assert not trace["prior_changes"] and not trace["context_changes"]
                assert all(t == 4700 for t, _ in trace["early"])
                assert all(t == 4350 for t, _ in trace["veto"])
                assert trace["motion"] == target["native_motion"]
                if treatment == "prior_only":
                    assert trace["veto"] == observations[scene, pose, command, "intact"]["veto"]
            summary = summarize(labels, observations)
            arms[arm] = {"summary": summary, "probes": raw["probes"]}
            exact = {name: sum(g["exact"] for g in summary[name]["intact"].values()) for name in SCENES}
            print(seed, arm, exact, file=sys.stderr, flush=True)
        starts.append({"seed": seed, "arms": arms})
    assert len(budgets) == 1
    complete = {}
    for arm in pilot.ARMS:
        complete[arm] = {family: sum(all(g["exact"] == g["witnessed"] == g["denominator"]
                                       for g in row["arms"][arm]["summary"][family]["intact"].values())
                                    for row in starts) for family in SCENES}
    return {
        "source": "9e65914",
        "sha256_dataset": prior.sha(args.dataset),
        "sha256_families": prior.sha(args.families),
        "sha256_training_archive": prior.sha(result),
        "sha256_native": prior.sha(args.native),
        "sources": {name: prior.sha(HERE / name) for name in ("PLAN.md", "study.py", "../src/main.rs", "../src/rule.rs")},
        "probe_order": list(inputs),
        "labels": [labels[scene, pose, command] for scene, pose, command, _ in inputs],
        "physical_repeats": [(scene, pose, command, n) for (scene, pose, command), n in exposures.items()],
        "cells_contacts": budgets.pop(),
        "complete": complete,
        "both_families": {arm: all(n >= 2 for n in record.values()) for arm, record in complete.items()},
        "starts": starts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--families", required=True, type=Path)
    parser.add_argument("--native", type=Path, default=HERE / "../target/release/nerva-tolerant-context")
    parser.add_argument("--output", type=Path, default=HERE / "results/evaluation.json.gz")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.verify:
        parser.error("output already exists, use --verify or choose a new --output")
    results = assess(args)
    payload = (json.dumps(results, separators=(",", ":"), sort_keys=True) + "\n").encode()
    if args.verify:
        with gzip.open(args.output, "rt") as source:
            original = json.load(source)
        if results.pop("sha256_native") != original.pop("sha256_native"):
            print("Executable checksum differs for this rebuild.", file=sys.stderr)
        assert original == json.loads(json.dumps(results)), "exact study mismatch"
        print("Exact independent-scene evaluation verified.")
    else:
        with args.output.open("xb") as target:
            target.write(gzip.compress(payload, mtime=0))


if __name__ == "__main__":
    main()
