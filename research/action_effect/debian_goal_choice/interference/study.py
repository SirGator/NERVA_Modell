"""Measure preservation of inactive anchor associations while other effects are remapped."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from ..online.live import ports
from ..reversal import study as reversal


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
BINARY = HERE.parents[2] / "target/release/nerva-debian-goal-arrival-live"
SEEDS = range(94001, 94009)
FAMILIES = ("separate", "overlap")
ARMS = ("chronological", "reversal")
MODES = ("confirmed", "pair")
GOALS = ("a", "b", "anchor_a", "anchor_b", "wait")
STOPS = (72, 96, 120)
OPPOSITE = {"a": "b", "b": "a"}


def stimuli(family):
    _, recorded = reversal.canonical_triplet()
    values = {name: recorded[name]["pulses"] for name in ("a", "b", "wait")}
    require({address for pulses in values.values() for _, address in pulses} == {342, 344}, "unexpected source field")
    offsets = {342: 294, 344: 296 if family == "separate" else 344}
    for key in "ab":
        values["anchor_" + key] = [[t, offsets[a]] for t, a in values[key]]
    return values


def run(case):
    seed, family, arm, mode = case
    grouped = ports(seed)
    values = stimuli(family)
    random = Random(seed ^ 0xC863B4)
    with TemporaryDirectory(prefix="nerva-anchor-") as temp, Popen([BINARY], stdin=PIPE, stdout=PIPE, cwd=temp) as proc:
        def request(kind, **kwargs):
            reply = exchange(proc, {"op": kind, **kwargs})
            require(reply["op"] == kind, f"unexpected {kind} reply")
            return reply

        def probe():
            choices = {}
            features = {}
            for key in GOALS:
                result = request("probe", goal={"pulses": values[key], "feedback_us": 25_000})["decision"]
                active = [g for g, vote in result["votes"].items() if vote >= init["quorum"]]
                require(result["choice"] == (active[0] if len(active) == 1 else "abstain"), "motor decision mismatch")
                require(not result["motors"] and not result["changes"], "mutating readout")
                choices[key] = {"choice": result["choice"], "votes": result["votes"], "plan": result["plan"], "digest": runner.digest(result)}
                features[key] = [a for _, a in result["features"]]
            return choices, features

        init = request("init", seed=seed, mode=mode, motor_groups=grouped)
        initial, features = probe()
        main_carriers = set(features["a"] + features["b"])
        anchor_carriers = set(features["anchor_a"] + features["anchor_b"])
        overlap = sorted(main_carriers & anchor_carriers)
        require(bool(overlap) == (family == "overlap") and main_carriers != anchor_carriers, "native feature overlap manipulation failed")
        changes = []
        probes = {"0": initial}
        for block in range(1, STOPS[-1] + 1):
            keys = GOALS if block <= STOPS[0] else ("a", "b", "wait")
            for cue in random.sample(keys, len(keys)):
                key = cue[-1] if cue.startswith("anchor") else cue
                if cue.startswith("anchor") or (key in "ab" and arm == "reversal" and 72 < block <= 96):
                    key = OPPOSITE[key]
                reply = request("experience", episode={"motor_ports": grouped.get(key, []), "pulses": values[cue], "feedback_us": 25_000})
                changes.append({"block": block, "cue": cue, "trace": runner.digest(reply["trace"])})
            if block in STOPS:
                probes[str(block)] = probe()[0]
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native model did not exit cleanly")
    return {"seed": seed, "family": family, "arm": arm, "mode": mode, "init": init,
            "features": features, "overlap": overlap, "acquisition": changes, "probes": probes}


def measure():
    native = checksum(BINARY)
    source = checksum(Path(__file__))
    plan = checksum(HERE / "PLAN.md")
    visual = runner.digest({family: stimuli(family) for family in FAMILIES})
    with ThreadPoolExecutor(max_workers=4) as pool:
        cases = product(SEEDS, FAMILIES, ARMS, MODES)
        records = list(pool.map(run, cases))
    require(native == checksum(BINARY) and source == checksum(Path(__file__)), "experiment files changed during the run")
    return {"native": native, "plan": plan, "source": source, "visual": visual, "records": records}


def evaluate(bundle):
    counts = Counter()
    for record in bundle["records"]:
        family, arm, mode = (record[k] for k in ("family", "arm", "mode"))
        trials = record["probes"]
        acquired = True
        remapped = True
        retained = True
        for block in STOPS:
            result = trials[str(block)]
            wanted = ("b", "a") if arm == "reversal" and block == 96 else ("a", "b")
            main = tuple(result[k]["choice"] for k in "ab") == wanted
            anchor = tuple(result[k]["choice"] for k in ("anchor_a", "anchor_b")) == ("b", "a")
            quiet = result["wait"]["choice"] == "abstain" and not result["wait"]["plan"]
            counts[family, arm, mode, str(block), "main"] += main and quiet
            counts[family, arm, mode, str(block), "anchor"] += anchor and quiet
            if block == 72:
                acquired = main and anchor and quiet
            else:
                remapped &= main and quiet
                retained &= anchor and quiet
        counts[family, arm, mode, "joint", "acquired"] += acquired
        counts[family, arm, mode, "joint", "remapped"] += acquired and remapped
        counts[family, arm, mode, "joint", "retained"] += acquired and retained
        counts[family, arm, mode, "joint", "all"] += acquired and remapped and retained
    require(len(bundle["records"]) == len(SEEDS) * 8, "wrong number of anchor histories")
    passed = counts["overlap", "reversal", "confirmed", "joint", "all"] >= 6
    return {"passed": passed, "rows": [
        {"family": f, "arm": a, "mode": m, "checkpoint": b, "metric": k, "successes": count, "starts": len(SEEDS)}
        for (f, a, m, b, k), count in sorted(counts.items())
    ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    mode = parser.parse_args().mode
    if mode == "record":
        RESULTS.mkdir(exist_ok=True)
        require(not ARCHIVE.exists(), "record would replace an earlier result")
        bundle = measure()
        result = evaluate(bundle)
        runner.save(ARCHIVE, bundle)
        runner.save(RESULTS / "summary.json", result)
    else:
        bundle = runner.load(ARCHIVE)
        result = evaluate(bundle)
        require(result == runner.load(RESULTS / "summary.json"), "summary differs")
        if mode == "replay":
            require(measure() == bundle, "continuous history differs on replay")
    print(f"{len(bundle['records'])} histories, overlap-retention gate {result['passed']}")


if __name__ == "__main__":
    main()
