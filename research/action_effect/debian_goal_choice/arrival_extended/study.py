"""Held-out starts for the fixed 72/24/24 arrival-confirmation replay."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from ..arrival import study as arrival
from ..reversal import study as reversal

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = range(93701, 93713)
ENDPOINTS = (72, 96, 120)
ARMS = ("chronological", "late")


def cases():
    _, physical = reversal.canonical_triplet()
    opposite = {"a": "b", "b": "a", "wait": "wait"}
    for seed, arm, mode in product(SEEDS, ARMS, arrival.MODES):
        job = reversal.paired_jobs(seed, physical)["chronological"]
        if arm == "late":
            groups = {tuple(p): k for k, p in job["motor_groups"].items()} | {(): "wait"}
            episodes = job["episodes"].copy()
            for block in range(72, 96):
                interval = slice(3 * block, 3 * (block + 1))
                updated = []
                for episode in episodes[interval]:
                    action = groups[tuple(episode["motor_ports"])]
                    updated.append({**episode, "pulses": physical[opposite[action]]["pulses"]})
                require(Counter(runner.encode(e["pulses"]) for e in updated) ==
                        Counter(runner.encode(e["pulses"]) for e in episodes[interval]), "changed block dose")
                episodes[interval] = updated
            job = {**job, "episodes": episodes}
        yield seed, arm, mode, {"mode": mode, "job": job}


def run():
    version = checksum(arrival.BINARY)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(arrival.measure, cases()))
    require(version == checksum(arrival.BINARY), "binary changed")
    return {"records": records, "binary": version, "parent": checksum(arrival.ARCHIVE),
            "plan": checksum(HERE / "PLAN.md"), "source": checksum(Path(__file__))}


def summary(bundle):
    counts = Counter()
    runs = {}
    for record in bundle["records"]:
        arm, mode, seed = record["arm"], record["mode"], record["seed"]
        analyses = {}
        require((arm, mode, seed) not in runs, "repeated arm")
        for at in [{"blocks": 0, "after": record["before"]}, *record["checkpoints"]]:
            block = at["blocks"]
            a, b, wait = at["after"]
            reverse = arm == "late" and 72 < block <= 96
            needed = ("b", "a") if reverse else ("a", "b")
            require(wait["choice"] == "abstain" and not wait["plan"], "wait response")
            analyses[block] = (a["choice"], b["choice"]) == needed
            counts[arm, mode, block] += analyses[block]
        require(set(ENDPOINTS) <= analyses.keys(), "missing endpoint")
        counts[arm, mode, "joint"] += all(analyses[at] for at in ENDPOINTS)
        runs[arm, mode, seed] = record
    require(set(runs) == set(product(ARMS, arrival.MODES, SEEDS)), "incomplete panel")
    for mode, seed in product(arrival.MODES, SEEDS):
        a = runs["late", mode, seed]
        b = runs["chronological", mode, seed]
        require(a["graph"] == b["graph"] and a["before"] == b["before"] and
                a["acquisition"][:72*3] == b["acquisition"][:72*3], "pre-intervention histories disagreed")
    joint = counts["late", "confirmed", "joint"]
    passed = (joint >= 9 and joint >= counts["late", "pair", "joint"] + 3 and
              counts["chronological", "confirmed", "joint"] >= 9 and
              not any(v for (arm, mode, at), v in counts.items() if mode in ("disconnected", "frozen")))
    return {"passed": passed, "rows": [
        {"arm": arm, "mode": mode, "block": block, "successes": counts[arm, mode, block], "starts": len(SEEDS)}
        for arm, mode, block in product(ARMS, arrival.MODES, (0, 16, 24, 48, *ENDPOINTS, "joint"))
    ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    mode = parser.parse_args().mode
    if mode == "record":
        RESULTS.mkdir(exist_ok=True)
        require(not ARCHIVE.exists(), "record would replace an earlier result")
        bundle = run()
        report = summary(bundle)
        runner.save(ARCHIVE, bundle)
        runner.save(RESULTS / "summary.json", report)
    else:
        bundle = runner.load(ARCHIVE)
        report = summary(bundle)
        require(report == runner.load(RESULTS / "summary.json"), "summary differs")
        if mode == "replay":
            require(run() == bundle, "continuous history differs on replay")
    print(f"{len(bundle['records'])} histories, gate {report['passed']}")


if __name__ == "__main__":
    main()
