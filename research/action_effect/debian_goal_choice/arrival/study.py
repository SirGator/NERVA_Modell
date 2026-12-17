"""Compare local arrival confirmation and standard pairing on fixed exposures."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import check_output

from baby0.vm import require
from ndm0.host import execute
from neural_scaling import runner
from temporal_access.study import checksum

from ..write_read import capture as phase

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
BINARY = phase.LAB / "target/release/nerva-debian-goal-arrival"
MODES = ("pair", "confirmed", "disconnected", "frozen")
ENDPOINTS = (48, 96, 120)


def cases():
    for seed, arm, mode, request in phase.cases():
        if mode == "reference":
            for candidate in MODES:
                yield seed, arm, candidate, {**request, "mode": candidate}


def measure(case):
    seed, arm, mode, request = case
    result, resources = execute(request, 180, BINARY)
    require(result is not None, f"native {seed} {arm} {mode} failed {resources}")
    require(len(result["acquisition"]) == len(request["job"]["episodes"]), "lost experience")
    for trace, episode in zip(result["acquisition"], request["job"]["episodes"], strict=True):
        require(trace["motors"] == [[22_000, p] for p in episode["motor_ports"]], "lost actuation")
        require(trace["receptors"] == [[episode["feedback_us"] + t, a] for t, a in episode["pulses"]], "lost receptor drive")
        require(mode != "frozen" or not trace["changes"], "frozen weight changes")
    return {"seed": seed, "arm": arm, "mode": mode, "request": runner.digest(request), **result}


def sources():
    paths = (Path(__file__), HERE / "PLAN.md", HERE / "Cargo.toml", HERE / "Cargo.lock", HERE / "src/main.rs", phase.ARCHIVE)
    return phase.sources() | {str(p.relative_to(phase.LAB)): checksum(p) for p in paths}


def run():
    version = sources()
    binary = checksum(BINARY)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(measure, cases()))
    require(version == sources() and binary == checksum(BINARY), "changed inputs")
    return {"sources": version, "binary": binary, "records": records,
            "core": check_output(["git", "-C", phase.LAB.parents[1] / "NERVA", "rev-parse", "HEAD"], text=True).strip()}


def summarize(bundle):
    records = bundle["records"]
    require(len(records) == 96, "wrong number of continuous histories")
    counts = Counter()
    baselines = {}
    analyzed = 0
    for record in records:
        arm, mode = record["arm"], record["mode"]
        inventory = tuple(record[key] for key in ("cells", "contacts", "graph", "quorum"))
        require(baselines.setdefault(record["seed"], inventory) == inventory, "initial graph differed")
        endpoints = []
        for check in [{"blocks": 0, "after": record["before"]}, *record["checkpoints"]]:
            block = check["blocks"]
            a, b, wait = check["after"]
            for item in (a, b, wait):
                quorum = record["quorum"]
                choices = [key for key, value in item["votes"].items() if value >= quorum]
                require(item["choice"] == (choices[0] if len(choices) == 1 else "abstain"), "motor decision mismatch")
                require(not item["motors"] and not item["changes"], "mutating readout")
            require(wait["choice"] == "abstain", "active wait goal")
            flip = arm == "late" and 48 < block <= 96
            original = (a["choice"], b["choice"]) == ("a", "b")
            opposite = (a["choice"], b["choice"]) == ("b", "a")
            correct = opposite if flip else original
            counts[arm, mode, block, "correct"] += correct
            counts[arm, mode, block, "double"] += sum(item["votes"]["a"] >= quorum and item["votes"]["b"] >= quorum for item in (a, b))
            if block in ENDPOINTS:
                endpoints.append(block if correct else None)
            analyzed += 3
        counts[arm, mode, "joint", "correct"] += tuple(endpoints) == ENDPOINTS
    def correct(arm, mode, block):
        return counts[arm, mode, block, "correct"]
    passed = (
        correct("late", "confirmed", 48) >= 9
        and correct("late", "confirmed", "joint") >= 9
        and correct("late", "confirmed", "joint") >= correct("late", "pair", "joint") + 3
        and correct("chronological", "confirmed", "joint") >= 9
        and not any(correct(arm, mode, at) for arm in ("chronological", "late") for mode in ("frozen", "disconnected") for at in (0, 16, 24, 48, 72, 96, 120))
    )
    return {"passed": passed, "traces": analyzed, "histories": len(records), "rows": [
        {"arm": arm, "mode": mode, "block": block, "correct_pairs": correct(arm, mode, block),
         "double_quorum_goals": counts[arm, mode, block, "double"], "starts": 12}
        for arm in ("chronological", "late") for mode in MODES for block in (0, 16, 24, 48, 72, 96, 120, "joint")
    ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    mode = parser.parse_args().mode
    summary = RESULTS / "summary.json"
    if mode == "record":
        RESULTS.mkdir(exist_ok=True)
        require(not ARCHIVE.exists() and not summary.exists(), "record would replace an earlier result")
        bundle = run()
        report = summarize(bundle)
        runner.save(ARCHIVE, bundle)
        summary.write_text(runner.encode(report).decode() + "\n")
    else:
        bundle = runner.load(ARCHIVE)
        report = summarize(bundle)
        require(runner.encode(report).decode() + "\n" == summary.read_text(), "summary differs")
        if mode == "replay":
            require(run() == bundle, "continuous history differs on replay")
    print(f"{report['histories']} histories, {report['traces']} goal traces, gate {report['passed']}")


if __name__ == "__main__":
    main()
