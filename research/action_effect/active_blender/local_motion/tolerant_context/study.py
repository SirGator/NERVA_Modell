#!/usr/bin/env python3
"""Examine same-budget native forecasts from a fixed physical camera protocol."""

import argparse
import gzip
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("antecedent_context", HERE / "../context_copy_forecast/study.py")
prior = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prior)
ARMS = {
    "exact_address": (False, True),
    "overlap": (True, True),
    "frozen": (True, False),
}


def shifted_fixture(path, unshifted):
    if path is None:
        return {}, {}
    with gzip.open(path, "rt") as source:
        capture = json.load(source)
    assert capture["offset"] == [-0.03125, 0.015625]
    lap, = capture["sessions"]
    inputs, expected = {}, {}
    prior_pose = 0
    for step, row in enumerate(lap["rows"], 1):
        assert row["step"] == step
        assert row["before_pose"] == prior_pose
        prior_pose = row["after_pose"]
        motor = prior.MOTORS[row["event"]["event"]] if row["event"] else None
        assert motor == unshifted[step]["motor"]
        assert row["reports"] == ([] if motor is None else [[row["key"]], []])
        inputs[step] = {
            "before": capture["stimuli"][row["before"]],
            "after": capture["stimuli"][row["after"]],
            "motor": motor,
        }
        change = row["after_pose"] - row["before_pose"]
        direction = [int(change < 0)] if change else []
        assert direction == unshifted[step]["side"]
        expected[step] = {"side": direction, "motor": motor}
    assert sorted(inputs) == list(range(1, 13))
    assert len({tuple(map(tuple, inputs[k]["before"])) for k in (2, 3, 4, 8, 9)}) > 1
    return inputs, expected


def make_probes(panels):
    requests = {}
    for family, stimuli in panels.items():
        for step, input_pair in stimuli.items():
            requests[family, step, "intact"] = input_pair
            requests[family, step, "veto_cut"] = {**input_pair, "veto_cut": True}
            if family == "shift" and step in prior.GROUPS["boundary"]:
                requests[family, step, "tonic_cut"] = {**input_pair, "tonic_cut": True}
                requests[family, step, "feedback_withheld"] = {**input_pair, "after": []}
    return requests


def sides(trace, field="early"):
    return [side for _, side in trace[field]]


def summarize(expected, measured, family):
    support = {}
    for name, steps in prior.GROUPS.items():
        intact = [measured[family, step, "intact"] for step in steps]
        surgical = [measured[family, step, "veto_cut"] for step in steps]
        signs = [expected[step]["side"] for step in steps]
        support[name] = {
            "denominator": len(signs),
            "exact": sum(sides(trace) == sign for trace, sign in zip(intact, signs)),
            "false_silence": sum(bool(sign) and not trace["early"] for trace, sign in zip(intact, signs)),
            "wrong_sign": sum(bool(sign) and bool(trace["early"]) and sides(trace) != sign
                              for trace, sign in zip(intact, signs)),
            "false_motion": sum(not sign and bool(trace["early"]) for trace, sign in zip(intact, signs)),
            "witness": sum(sides(trace, "delivered") == sign for trace, sign in zip(intact, signs)),
            "veto_cut_exact": sum(sides(trace) == sign for trace, sign in zip(surgical, signs)),
            "veto_cut_false_motion": sum(not sign and bool(trace["early"]) for trace, sign in zip(surgical, signs)),
        }
    if family == "shift":
        blocked = [step for step in prior.GROUPS["boundary"] if not expected[step]["side"]]
        support["causal"] = {
            "veto_cut_rescinded_silence": sum(
                not measured[family, step, "intact"]["early"]
                and bool(measured[family, step, "veto_cut"]["early"])
                for step in blocked
            ),
            "tonic_cut_rescinded_silence": sum(
                not measured[family, step, "intact"]["early"]
                and bool(measured[family, step, "tonic_cut"]["early"])
                for step in blocked
            ),
            "after_withheld_exact_early": sum(
                measured[family, step, "intact"]["early"] == measured[family, step, "feedback_withheld"]["early"]
                for step in prior.GROUPS["boundary"]
            ),
        }
    return support


def covered(summary):
    physical = summary["unshifted"]
    if "shift" not in summary:
        return False
    shifted = summary["shift"]
    return (
        physical["boundary"]["exact"] == 4 and physical["center"]["exact"] == 2
        and physical["intermediate"]["exact"] >= 3 and physical["wait"]["exact"] == 2
        and shifted["boundary"]["exact"] == 4 and shifted["wait"]["exact"] == 2
        and shifted["center"]["exact"] + shifted["intermediate"]["exact"] >= 5
        and shifted["causal"]["veto_cut_rescinded_silence"] >= 2
        and shifted["causal"]["after_withheld_exact_early"] == 4
        and all(part["witness"] == part["denominator"] for group in (physical, shifted)
                for name, part in group.items() if name != "causal")
    )


def study(args):
    original, expected, _, _ = prior.fixture(args.dataset)
    same_scene, expected_shift = shifted_fixture(args.shift, expected)
    panels = {"unshifted": original}
    observer = {"unshifted": expected}
    if same_scene:
        panels["shift"] = same_scene
        observer["shift"] = expected_shift
    probes = make_probes(panels)
    starts = []
    budgets = set()
    for seed in prior.SEEDS:
        acquisition = prior.order(seed)
        arms = {}
        for arm, (pooled, learning) in ARMS.items():
            tissue = prior.evaluate(args.native, {
                "seed": seed, "pooled": pooled, "learning": learning,
                "training": [original[i] for i in acquisition],
                "probes": list(probes.values()),
            })
            budgets.add((tissue["cells"], tissue["contacts"]))
            assert len(tissue["training"]) == len(acquisition)
            for step, episode in zip(acquisition, tissue["training"]):
                assert sides(episode, "delivered") == expected[step]["side"]
                assert episode["motion"] == expected[step]["motion"]
                assert learning or episode["prior_changes"] == episode["context_changes"] == 0
            observations = dict(zip(probes, tissue["probes"], strict=True))
            for (family, step, intervention), answer in observations.items():
                target = observer[family][step]
                copies = target["motor"]
                assert answer["copies"] == ([[4000, 8*copies+i] for i in range(8)] if copies is not None else [])
                assert not answer["context_changes"] and not answer["prior_changes"]
                assert all(t == 4700 for t, _ in answer["early"])
                assert all(t == 4350 for t, _ in answer["veto"])
                if intervention == "feedback_withheld":
                    assert not answer["delivered"] and answer["motion"] == [0, 0]
                elif family == "unshifted":
                    assert answer["motion"] == target["motion"]
            summary = {family: summarize(labels, observations, family) for family, labels in observer.items()}
            arms[arm] = {"summary": summary, "covered": covered(summary), **tissue}
            statuses = {f: {k: v["exact"] for k, v in stats.items() if k != "causal"}
                        for f, stats in summary.items()}
            print(seed, arm, statuses, "joint", arms[arm]["covered"], file=sys.stderr, flush=True)
        starts.append({"seed": seed, "acquisition": acquisition, "arms": arms})
    assert len(budgets) == 1
    joint = {arm: sum(row["arms"][arm]["covered"] for row in starts) for arm in ARMS}
    gain = None
    if args.shift is not None:
        def score(arm, groups):
            return sum(row["arms"][arm]["summary"]["shift"][key]["exact"]
                       for row in starts for key in groups)
        gain = score("overlap", ("boundary",)) - score("exact_address", ("boundary",)) >= 2 and (
            score("overlap", ("center", "intermediate")) >= score("exact_address", ("center", "intermediate"))
        )
    paths = ("PLAN.md", "Cargo.toml", "Cargo.lock", "src/main.rs", "src/rule.rs",
             "capture_shift.py", "study.py", "../context_copy_forecast/study.py", "../native/src/graph.rs")
    return {
        "physical_source": "63088d8bf8efe2021bb392deae34a6146b8924e9",
        "core": "6080dca17177925178b4e64656757a212420207e",
        "sha256_dataset": prior.sha(args.dataset),
        "sha256_shift": prior.sha(args.shift) if args.shift else None,
        "sha256_native": prior.sha(args.native),
        "sources": {name: prior.sha(HERE / name) for name in paths},
        "probe_order": list(probes),
        "expected": observer,
        "joint": joint,
        "joint_passed": joint["overlap"] >= 2,
        "overlap_gain": gain,
        "starts": starts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--shift", type=Path)
    parser.add_argument("--native", type=Path, default=HERE / "target/release/nerva-tolerant-context")
    parser.add_argument("--output", type=Path, default=HERE / "results/study.json.gz")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.verify:
        parser.error("output already exists, use --verify or choose a new --output")
    result = study(args)
    payload = (json.dumps(result, separators=(",", ":"), sort_keys=True) + "\n").encode()
    if args.verify:
        with gzip.open(args.output, "rt") as source:
            original = json.load(source)
        if result.pop("sha256_native") != original.pop("sha256_native"):
            print("Executable checksum differs for this rebuild.", file=sys.stderr)
        assert original == json.loads(json.dumps(result)), "exact study mismatch"
        print("Exact three-start physical replay verified.")
    else:
        with args.output.open("xb") as target:
            target.write(gzip.compress(payload, mtime=0))


if __name__ == "__main__":
    main()
