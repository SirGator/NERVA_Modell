"""Probe contextual recall from paired frozen action-effect states."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from action_effect.study import BINARY, assert_that, choice, request
from ndm0.host import execute
from neural_scaling import runner
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SEEDS = range(91301, 91305)
FAMILIES = range(91361, 91364)
ARMS = ("normal", "frozen", "swapped")
THRESHOLDS = ("1.00", "0.92", "0.84")
PHASES = ("before", "after")


def design():
    return list(product(SEEDS, FAMILIES, ARMS))


def measure(case):
    seed, family, arm = case
    job = request(seed, family, True, arm)
    job["reserve"] = True
    data, cost = execute(job, 120, BINARY)
    assert_that(data is not None, f"Native reserve fork failed {case}: {cost}")
    assert_that((data["cells"], len(data["edges"])) == (208, 5648), "Resource change")
    flipped = job["flip"] ^ (arm == "swapped")
    for (context, action), pulse in zip(job["exposure"], data["exposure"], strict=True):
        assert_that(
            pulse["executed"] == action
            and pulse["feedback"]
            and pulse["effect"][0] == context ^ action ^ flipped,
            "Physical exposure mismatch",
        )
    probes = {}
    for phase in PHASES:
        variants = data[phase]
        assert_that(
            tuple(v["threshold"] for v in variants) == THRESHOLDS, "Missing thresholds"
        )
        reference = variants[0]["probes"]
        for variant in variants:
            rows = []
            for unchanged, trial in zip(reference, variant["probes"], strict=True):
                result, reference_result = trial["result"], unchanged["result"]
                identity = (trial["context"], trial["motor"], trial["mode"])
                assert_that(
                    identity
                    == (unchanged["context"], unchanged["motor"], unchanged["mode"]),
                    "Probe differed from the matched fork",
                )
                for key in ("executed", "effect", "copies", "relays"):
                    assert_that(
                        result[key] == reference_result[key], f"Upstream {key} changed"
                    )
                assert_that(
                    not result["feedback"] and not result["changes"],
                    "Learning in probe",
                )
                context, motor, mode = identity
                expected = (
                    context ^ motor ^ flipped
                    if mode == "normal" and None not in identity
                    else -1
                )
                chosen = choice(result["predicted_counts"])
                rows.append(
                    {
                        "identity": list(identity),
                        "expected": expected,
                        "choice": chosen,
                        "counts": result["predicted_counts"],
                        "spikes": len(result["senses"]),
                        "relay_spikes": len(result["relays"]),
                    }
                )
            probes[f"{phase}:{variant['threshold']}"] = rows
    return {
        "seed": seed,
        "family": family,
        "arm": arm,
        "graph": runner.digest(data["edges"]),
        "native": runner.digest(data),
        "probes": probes,
    }


def report(records):
    assert_that(
        [(r["seed"], r["family"], r["arm"]) for r in records] == design(),
        "Incomplete grid",
    )
    summary = []
    for arm, phase, threshold in product(ARMS, PHASES, THRESHOLDS):
        sets = [r["probes"][f"{phase}:{threshold}"] for r in records if r["arm"] == arm]
        attempts = [p for group in sets for p in group if p["expected"] >= 0]
        assert_that(len(attempts) == 4 * len(sets), "Missing contextual probes")
        complete = sum(
            all(
                p["choice"] == p["expected"] and (p["expected"] >= 0 or not p["spikes"])
                for p in group
            )
            for group in sets
        )
        summary.append(
            {
                "arm": arm,
                "phase": phase,
                "threshold": threshold,
                "sessions": len(sets),
                "complete": complete,
                "correct": sum(p["choice"] == p["expected"] for p in attempts),
                "wrong": sum(
                    p["choice"] >= 0 and p["choice"] != p["expected"] for p in attempts
                ),
                "silent": sum(not any(p["counts"]) for p in attempts),
                "isolated_active": sum(
                    bool(p["spikes"])
                    for group in sets
                    for p in group
                    if p["expected"] < 0
                ),
            }
        )
    index = {(r["arm"], r["phase"], r["threshold"]): r for r in summary}
    learned = index["normal", "after", "0.92"]
    baseline = index["normal", "after", "1.00"]
    new_wrong = sum(
        after["choice"] >= 0
        and after["choice"] != after["expected"]
        and (before["choice"] < 0 or before["choice"] == before["expected"])
        for record in records
        if record["arm"] == "normal"
        for before, after in zip(
            record["probes"]["after:1.00"], record["probes"]["after:0.92"], strict=True
        )
        if after["expected"] >= 0
    )
    passed = (
        learned["complete"] >= 6
        and learned["complete"] - baseline["complete"] >= 3
        and new_wrong == 0
        and index["normal", "before", "0.92"]["complete"] <= 1
        and index["frozen", "after", "0.92"]["complete"] <= 1
    )
    return summary, {
        "passed": passed,
        "new_wrong": new_wrong,
        "complete_gain": learned["complete"] - baseline["complete"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="use the independent 0.84 confirmation cohort",
    )
    args = parser.parse_args()
    if args.confirm:
        from .confirm import run

        run(args.command)
        return
    archive = RESULTS / "observations.json.gz"
    if args.command == "run":
        RESULTS.mkdir()
    else:
        original = runner.load(archive)
    if args.command == "verify":
        records = original
    else:
        with ThreadPoolExecutor(max_workers=4) as pool:
            records = list(pool.map(measure, design()))
        if args.command == "replay":
            assert_that(records == original, "Native reserve replay differs")
    table, decision = report(records)
    if args.command == "run":
        runner.save(archive, records)
        write(RESULTS / "summary.csv", table)
        runner.save(RESULTS / "decision.json", decision)
    else:
        assert_that(runner.load(RESULTS / "decision.json") == decision, "Gate mismatch")
        with TemporaryDirectory() as temp:
            csv = Path(temp) / "summary.csv"
            write(csv, table)
            assert_that(
                csv.read_bytes() == (RESULTS / "summary.csv").read_bytes(),
                "Table mismatch",
            )
    print(len(records), "paired native acquisition histories", decision)


if __name__ == "__main__":
    main()
