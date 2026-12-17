"""Probe inverse action associations from archived physical Debian receptor pulses."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory

from action_effect.debian_recall import study as recall
from action_effect.study import assert_that
from ndm0.host import execute
from neural_scaling import runner
from selectivity.tables import write
from temporal_access.study import checksum


HERE = Path(__file__).resolve().parent
LAB = recall.LAB
BINARY = LAB / "target/release/nerva-debian-goal-choice"
RESULTS = HERE / "results"
SEEDS = range(93521, 93525)
LABELS = ("a", "b", "wait")
ARMS = ("chronological", "frozen", "swapped", "trace_off", "first_repeat", "first_only")


def request(seed, physical, arm):
    order = Random(seed ^ 0xDEB1A601).sample(range(16), 16)
    groups = {"a": sorted(order[:8]), "b": sorted(order[8:])}
    ports = {**groups, "wait": []}
    pulses = {action: row["pulses"] for action, row in physical.items()}
    if arm == "first_only":
        pulses = {action: recall.first_only(pulse) for action, pulse in pulses.items()}
    trained = {**pulses, "a": pulses["b"], "b": pulses["a"]} if arm == "swapped" else pulses
    rng = Random(seed ^ 0x326ACF69)
    actions = [action for _ in range(24) for action in rng.sample(LABELS, 3)]
    return {
        "seed": seed,
        "learning": arm != "frozen",
        "trace_enabled": arm != "trace_off",
        "veto": arm != "first_repeat",
        "motor_groups": groups,
        "episodes": [
            {"motor_ports": ports[action], "pulses": trained[action], "feedback_us": recall.WINDOW}
            for action in actions
        ],
        "probes": [
            {"pulses": pulses[action], "feedback_us": recall.WINDOW} for action in LABELS
        ],
    }


def verify_trace(result, episode, frozen):
    assert_that(result["motors"] == [[22_000, p] for p in episode.get("motor_ports", ())],
                "Motor delivery differs from replay request")
    assert_that(result["receptors"] == [[episode["feedback_us"] + t, a] for t, a in episode["pulses"]],
                "Sensor delivery differs from replay request")
    assert_that(not frozen or not result["changes"], "Plasticity ran in a frozen fork")


def verify_decision(result, groups):
    active = {port for _, port in result["plan"]}
    votes = {action: len(active.intersection(ports)) for action, ports in groups.items()}
    candidates = [action for action, vote in votes.items() if vote >= 6]
    assert_that(votes == result["votes"], "Native votes differ from neuronal spikes")
    assert_that(result["choice"] == (candidates[0] if len(candidates) == 1 else "abstain"),
                "Native output differs from fixed quorum rule")


def measure(case):
    seed, key, physical, arm = case
    job = request(seed, physical, arm)
    native, resources = execute(job, 120, BINARY)
    assert_that(native is not None, f"Native inverse replay failed {(seed, key, arm)}: {resources}")
    assert_that((native["cells"], native["contacts"], native["quorum"]) == (1952, 14608, 6),
                "Unexpected native tissue or quorum budget")
    for result, episode in zip(native["acquisition"], job["episodes"], strict=True):
        verify_trace(result, episode, arm == "frozen")
    for phase in ("before", "after"):
        for result, probe in zip(native[phase], job["probes"], strict=True):
            verify_trace(result, probe, True)
            verify_decision(result, job["motor_groups"])
    return {
        "seed": seed, "tile": key[0], "pointer": key[1], "arm": arm,
        "request": runner.digest(job), "groups": job["motor_groups"],
        "ports": [episode["motor_ports"] for episode in job["episodes"]],
        "exposure_pulses": sum(len(e["pulses"]) for e in job["episodes"]),
        **native,
    }


def analyze(records):
    rows = []
    for record in records:
        for phase in ("before", "after"):
            actions = {
                label: decision for label, decision in zip(LABELS, record[phase], strict=True)
            }
            chosen = tuple(actions[label]["choice"] for label in LABELS)
            quiet = chosen[2] == "abstain" and not actions["wait"]["plan"]
            rows.append({
                **{field: record[field] for field in ("seed", "tile", "pointer", "arm")},
                "phase": phase, "goal_a": chosen[0], "goal_b": chosen[1], "wait": chosen[2],
                "normal": int(quiet and chosen[:2] == ("a", "b")),
                "reverse": int(quiet and chosen[:2] == ("b", "a")),
                "wait_quiet": int(quiet),
                "ambiguous_goals": sum(all(v >= 6 for v in actions[key]["votes"].values()) for key in "ab"),
                "missing_goals": sum(all(v < 6 for v in actions[key]["votes"].values()) for key in "ab"),
                "changes": sum(e["changes"] for e in record["acquisition"]),
            })
    summary = []
    for arm, phase in product(ARMS, ("before", "after")):
        cohort = [r for r in rows if (r["arm"], r["phase"]) == (arm, phase)]
        summary.append({
            "arm": arm, "phase": phase, "cases": len(cohort),
            **{metric: sum(row[metric] for row in cohort) for metric in (
                "normal", "reverse", "wait_quiet", "ambiguous_goals", "missing_goals", "changes",
            )},
        })
    stats = {(row["arm"], row["phase"]): row for row in summary}
    decision = {
        "cases": stats["chronological", "after"]["cases"],
        "chronological": stats["chronological", "after"]["normal"],
        "before": stats["chronological", "before"]["normal"],
        "frozen": stats["frozen", "after"]["normal"],
        "swapped_normal": stats["swapped", "after"]["normal"],
        "swapped_reverse": stats["swapped", "after"]["reverse"],
        "trace_off": stats["trace_off", "after"]["normal"],
        "quiet_wait": stats["chronological", "after"]["wait_quiet"],
        "first_repeat": stats["first_repeat", "after"]["normal"],
        "first_only": stats["first_only", "after"]["normal"],
    }
    decision["passed"] = (decision["cases"] == decision["quiet_wait"] == 24
                          and min(decision["chronological"], decision["swapped_reverse"]) >= 18
                          and max(decision[k] for k in ("before", "frozen", "swapped_normal", "trace_off")) <= 1)
    return {"trials.csv": rows, "summary.csv": summary}, decision


def run_cases(cases):
    binary = checksum(BINARY)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(measure, cases))
    assert_that(binary == checksum(BINARY), "Native binary changed while running")
    groups = len(ARMS)
    for first in range(0, len(records), groups):
        matched = records[first:first + groups]
        base = matched[0]
        assert_that([row["arm"] for row in matched] == list(ARMS), "Arm order mismatch")
        for arm in matched:
            assert_that(all(arm[k] == base[k] for k in ("cells", "contacts", "graph", "ports", "groups")),
                        "Paired histories differ in anatomy or presentation order")
            assert_that(arm["arm"] == "first_only" or arm["exposure_pulses"] == base["exposure_pulses"],
                        "Paired histories differ in receptor dose")
    return binary, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    command = parser.parse_args().command
    physical = recall.sources()
    cases = [(seed, key, signals, arm) for seed, (key, signals), arm
             in product(SEEDS, physical.items(), ARMS)]
    archive_path = RESULTS / "observations.json.gz"
    if command == "run":
        assert_that(not archive_path.exists(), "Use a fresh result target")
        RESULTS.mkdir(exist_ok=True)
        binary, records = run_cases(cases)
    else:
        archive = runner.load(archive_path)
        for path, digest in archive["sources"].items():
            assert_that(checksum(LAB / path) == digest, f"Source changed: {path}")
        records = archive["records"]
        if command == "replay":
            _, replay = run_cases(cases)
            assert_that(records == replay, "Native deterministic replay differs")
    tables, decision = analyze(records)
    if command == "run":
        paths = (recall.PAIRED, recall.SENSOR, Path(recall.__file__), Path(__file__),
                 HERE / "PLAN.md", HERE / "Cargo.toml", HERE / "Cargo.lock", HERE / "src/main.rs")
        core = LAB.parents[1] / "NERVA"
        runner.save(archive_path, {
            "binary": binary,
            "core_commit": check_output(["git", "-C", core, "rev-parse", "HEAD"], text=True).strip(),
            "rustc": check_output(["rustc", "-V"], text=True).strip(),
            "sources": {str(path.relative_to(LAB)): checksum(path) for path in paths},
            "records": records,
        })
        runner.save(RESULTS / "decision.json", decision)
        for name, rows in tables.items():
            write(RESULTS / name, rows)
    else:
        assert_that(decision == runner.load(RESULTS / "decision.json"), "Recorded decision changed")
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                probe = Path(work) / name
                write(probe, rows)
                assert_that(probe.read_bytes() == (RESULTS / name).read_bytes(), f"Table differs: {name}")
    print(len(records), "native histories", decision)


if __name__ == "__main__":
    main()
