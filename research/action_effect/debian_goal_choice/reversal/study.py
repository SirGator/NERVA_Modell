"""Exact cumulative replays of acquisition, conflicting experience, and restoration."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory

from action_effect.debian_goal_choice.native import study as native
from action_effect.study import assert_that
from ndm0.host import execute
from neural_scaling import runner
from selectivity.tables import write
from temporal_access.study import checksum


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SEEDS = range(93601, 93613)
LABELS = native.LABELS
ARMS = ("reversal", "chronological")
ACQUIRED = 24
REVERSED = 72
RESTORED = 120
PROBES = (1, 4, 12, 24, 48)
STOPS = [ACQUIRED, *[ACQUIRED + p for p in PROBES], *[REVERSED + p for p in PROBES]]


def canonical_triplet():
    scenes = native.recall.sources()
    signatures = {
        runner.digest({label: row[label]["pulses"] for label in LABELS})
        for row in scenes.values()
    }
    assert_that(len(scenes) == 6 and len(signatures) == 1,
                "Canonical triplet requires six identical archived pulse forms")
    key = sorted(scenes)[0]
    return key, scenes[key]


def paired_jobs(seed, physical):
    initial = native.request(seed, physical, "chronological")
    groups = {**initial["motor_groups"], "wait": []}
    pulse = {label: row["pulses"] for label, row in physical.items()}
    opposite = {"a": "b", "b": "a", "wait": "wait"}
    rng = Random(seed ^ 0xDEB1A601)
    orders = [rng.sample(LABELS, len(LABELS)) for _ in range(RESTORED)]
    variants = {}
    for arm in ARMS:
        episodes = []
        for block, order in enumerate(orders):
            remap = opposite if arm == "reversal" and ACQUIRED <= block < REVERSED else None
            for label in order:
                effect = label if remap is None else remap[label]
                episodes.append({
                    "motor_ports": groups[label], "pulses": pulse[effect],
                    "feedback_us": native.recall.WINDOW,
                })
        variants[arm] = {**initial, "episodes": episodes}
    a = variants["reversal"]["episodes"]
    b = variants["chronological"]["episodes"]
    assert_that(a[:3 * ACQUIRED] == b[:3 * ACQUIRED], "Initial exposure differs by arm")
    assert_that(a[3 * REVERSED:] == b[3 * REVERSED:], "Restoration exposure differs by arm")
    for start in range(0, len(a), len(LABELS)):
        aa, bb = a[start:start + len(LABELS)], b[start:start + len(LABELS)]
        assert_that([e["motor_ports"] for e in aa] == [e["motor_ports"] for e in bb]
                    and Counter(runner.encode(e["pulses"]) for e in aa)
                    == Counter(runner.encode(e["pulses"]) for e in bb),
                    "Motor order or sensor dose differs over the block")
    return variants


def inspect_probes(traces, job):
    for trace, probe in zip(traces, job["probes"], strict=True):
        native.verify_trace(trace, probe, True)
        native.verify_decision(trace, job["motor_groups"])


def run_job(job):
    record, resources = execute(job, 120, native.BINARY)
    assert_that(record is not None, f"Continued replay failed: {resources}")
    assert_that((record["cells"], record["contacts"], record["quorum"]) == (1952, 14608, 6),
                "Unexpected native tissue budget or threshold")
    for trace, episode in zip(record["acquisition"], job["episodes"], strict=True):
        native.verify_trace(trace, episode, False)
    inspect_probes(record["before"], job)
    inspect_probes(record["after"], job)
    return record


def measure(case):
    seed, physical = case
    jobs = paired_jobs(seed, physical)
    full = {arm: run_job(job) for arm, job in jobs.items()}
    origin = full["reversal"]
    counterpart = full["chronological"]
    assert_that(origin["graph"] == counterpart["graph"] and origin["before"] == counterpart["before"],
                "Paired initial state differs")
    assert_that(runner.encode(origin["acquisition"][:3 * ACQUIRED])
                == runner.encode(counterpart["acquisition"][:3 * ACQUIRED]),
                "The common acquisition traces diverged")
    arms = {}
    for arm in ARMS:
        job = jobs[arm]
        longest = full[arm]
        checkpoint = []
        for blocks in STOPS:
            prefix_job = {**job, "episodes": job["episodes"][:len(LABELS) * blocks]}
            short = longest if blocks == RESTORED else run_job(prefix_job)
            end = len(prefix_job["episodes"])
            assert_that(short["graph"] == longest["graph"] and short["before"] == longest["before"],
                        "Initial state differs between nested jobs")
            assert_that(runner.encode(short["acquisition"]) == runner.encode(longest["acquisition"][:end]),
                        f"Byte comparison failed for {seed=}, {arm=}, {blocks=}")
            prior = STOPS[len(checkpoint) - 1] if checkpoint else 0
            checkpoint.append({
                "blocks": blocks, "request": runner.digest(prefix_job),
                "trace_prefix": runner.digest(short["acquisition"]),
                "segment_changes": sum(row["changes"] for row in short["acquisition"][len(LABELS) * prior:]),
                "after": short["after"],
            })
        arms[arm] = {"checkpoints": checkpoint, "acquisition": longest["acquisition"]}
    assert_that(arms["reversal"]["checkpoints"][0] == arms["chronological"]["checkpoints"][0],
                "The paired acquisition checkpoint differs before remapping")
    return {"seed": seed, "graph": origin["graph"], "before": origin["before"], "arms": arms}


def classify(votes):
    active = [label for label, score in votes.items() if score >= 6]
    if len(active) == 2:
        return "both"
    return active[0] if active else "missing"


def score(seed, arm, blocks, probes, changes):
    goals = dict(zip(LABELS, probes, strict=True))
    a, b = [classify(goals[key]["votes"]) for key in "ab"]
    quiet = int(not goals["wait"]["plan"] and goals["wait"]["choice"] == "abstain")
    return {
        "seed": seed, "arm": arm, "blocks": blocks,
        "goal_a": a, "goal_b": b, "wait_quiet": quiet,
        "normal": int(quiet and (a, b) == ("a", "b")),
        "reverse": int(quiet and (a, b) == ("b", "a")),
        "both_goals": (a, b).count("both"), "missing_goals": (a, b).count("missing"),
        "segment_changes": changes,
    }


def report(records):
    assert_that([row["seed"] for row in records] == list(SEEDS), "Unexpected seed set")
    rows = []
    for record in records:
        seed = record["seed"]
        rows.append(score(seed, "shared", 0, record["before"], 0))
        for arm in ARMS:
            outcome = record["arms"][arm]
            assert_that([cp["blocks"] for cp in outcome["checkpoints"]] == STOPS,
                        "Unexpected sequence of checkpoints")
            for cp in outcome["checkpoints"]:
                assert_that(cp["trace_prefix"] == runner.digest(outcome["acquisition"][:len(LABELS) * cp["blocks"]]),
                            "Stored cumulative trace prefix disagrees with full run")
                rows.append(score(seed, arm, cp["blocks"], cp["after"], cp["segment_changes"]))
    index = {(row["seed"], row["arm"], row["blocks"]): row for row in rows}
    joint = [seed for seed in SEEDS if all((index[seed, "reversal", ACQUIRED]["normal"],
                                          index[seed, "reversal", REVERSED]["reverse"],
                                          index[seed, "reversal", RESTORED]["normal"]))]
    control = [seed for seed in SEEDS if all(index[seed, "chronological", stop]["normal"]
                                             for stop in (ACQUIRED, REVERSED, RESTORED))]
    summary = []
    for arm, blocks in [("shared", 0)] + [(arm, stop) for arm in ARMS for stop in STOPS]:
        cohort = [index[seed, arm, blocks] for seed in SEEDS]
        summary.append({
            "arm": arm, "blocks": blocks, "net_starts": len(cohort),
            **{metric: sum(row[metric] for row in cohort) for metric in (
                "normal", "reverse", "wait_quiet", "both_goals", "missing_goals", "segment_changes",
            )},
        })
    decision = {
        "net_starts": len(SEEDS), "reversal_joint": len(joint),
        "chronological_joint": len(control),
        "wait_quiet": sum(row["wait_quiet"] for row in rows), "wait_probes": len(rows),
        "checked_cumulative_prefixes": len(SEEDS) * (2 * (len(STOPS) - 1) + 1),
    }
    decision["passed"] = (min(len(joint), len(control)) >= 9
                          and decision["wait_quiet"] == decision["wait_probes"])
    return {"checkpoints.csv": rows, "summary.csv": summary}, decision


def run_batch(physical):
    binary = checksum(native.BINARY)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(measure, [(seed, physical) for seed in SEEDS]))
    assert_that(binary == checksum(native.BINARY), "Native host changed during run")
    return binary, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    command = parser.parse_args().command
    key, physical = canonical_triplet()
    artifact = RESULTS / "observations.json.gz"
    if command == "run":
        assert_that(not artifact.exists(), "Use a fresh result target")
        RESULTS.mkdir(exist_ok=True)
        binary, records = run_batch(physical)
    else:
        archive = runner.load(artifact)
        for path, digest in archive["sources"].items():
            assert_that(checksum(native.LAB / path) == digest, f"Source changed: {path}")
        assert_that(list(key) == archive["canonical_scene"], "Physical source selection changed")
        records = archive["records"]
        if command == "replay":
            _, replay = run_batch(physical)
            assert_that(records == replay, "Native deterministic continuation differs")
    outputs, decision = report(records)
    if command == "run":
        paths = (native.recall.PAIRED, native.recall.SENSOR, Path(native.recall.__file__),
                 Path(native.__file__), native.HERE / "src/main.rs", native.HERE / "Cargo.toml",
                 native.HERE / "Cargo.lock", HERE / "PLAN.md", Path(__file__))
        core = native.LAB.parents[1] / "NERVA"
        runner.save(artifact, {
            "binary": binary, "canonical_scene": key, "records": records,
            "core_commit": check_output(["git", "-C", core, "rev-parse", "HEAD"], text=True).strip(),
            "rustc": check_output(["rustc", "-V"], text=True).strip(),
            "sources": {str(path.relative_to(native.LAB)): checksum(path) for path in paths},
        })
        runner.save(RESULTS / "decision.json", decision)
        for name, rows in outputs.items():
            write(RESULTS / name, rows)
    else:
        assert_that(decision == runner.load(RESULTS / "decision.json"), "Recorded decision changed")
        with TemporaryDirectory() as work:
            for name, rows in outputs.items():
                actual = Path(work) / name
                write(actual, rows)
                assert_that(actual.read_bytes() == (RESULTS / name).read_bytes(), f"Table differs: {name}")
    print(decision)


if __name__ == "__main__":
    main()
