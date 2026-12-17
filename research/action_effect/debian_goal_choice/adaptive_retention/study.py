"""One minute of continued native action learning with an unvisited context."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from ..adaptive_policy import study as policy
from ..intrinsic_native.study import binding


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = range(94401, 94407)
ARMS = ("local", "frozen", "uniform_ab")
AT = (0, 96, 480, 640)


def contexts(seed):
    home = "a" if seed % 2 else "b"
    other = policy.OPPOSITE[home]
    return [home, other] * 48 + [home] * 384 + [home, other] * 80


def native(seed, mode, table, tonic):
    groups = binding(seed, "intrinsic")
    states = {}
    visits = []
    with policy.process(mode, seed, groups) as (request, init):
        require(init["frame_us"] == 94_000, "unexpected simulated opportunity duration")

        def probes(step):
            states[str(step)] = []
            for scene, context in product(("pattern", "light"), "ab"):
                reply = policy.proposal(request, groups, "probe", tonic[scene, context], step + 1)
                states[str(step)].append({"scene":scene, "context":context, "action":reply["action"],
                                          "quorum_us":reply["quorum_us"], "hash":runner.digest(reply)})

        probes(0)
        for step, context in enumerate(contexts(seed), 1):
            proposed = policy.proposal(request, groups, "propose", tonic["pattern", context], step)
            action = proposed["action"]
            receipt = policy.feedback(request, step, mode, action, table["pattern", context, action])
            visits.append(policy.compact(step, context, mode, proposed, receipt, table))
            if step in AT:
                probes(step)
    return {"seed":seed, "mode":mode, "init":init, "visits":visits, "states":states}


def random(seed, table):
    rng = Random(seed ^ 0xFB74A12B)
    rows = []
    for step, context in enumerate(contexts(seed), 1):
        action = rng.choice("ab")
        rows.append({"step":step, "context":context, "action":action, "outcome":policy.classify(action, table["pattern", context, action])})
    return {"seed":seed, "mode":"uniform_ab", "visits":rows, "states":{}}


def measure():
    table, tonic = policy.source()
    files = (policy.BINARY, policy.CORPUS, policy.DETAILS, Path(policy.__file__), Path(__file__), HERE / "PLAN.md")

    def sources():
        return {p.name: checksum(p) for p in files}

    initial = sources()

    def run(case):
        seed, mode = case
        return random(seed, table) if mode == "uniform_ab" else native(seed, mode, table, tonic)

    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(run, product(SEEDS, ARMS)))
    require(sources() == initial, "experiment dependencies changed")
    return {"sources":initial, "records":records}


def score(bundle):
    counts = Counter()
    retained = Counter()
    runs = {}
    for rec in bundle["records"]:
        seed, mode = rec["seed"], rec["mode"]
        require((seed, mode) not in runs, "repeated seed and condition")
        runs[seed, mode] = rec
        calendar = contexts(seed)
        away = policy.OPPOSITE[calendar[0]]
        require(len(rec["visits"]) == len(calendar), "missing opportunity")
        for trial, context in zip(rec["visits"], calendar, strict=True):
            require(trial["context"] == context, "changed state schedule")
            block = "acquire" if trial["step"] <= 96 else "absent" if trial["step"] <= 480 else "return"
            counts[mode, block, trial["outcome"]] += 1
        for step, rows in rec["states"].items():
            for probe in rows:
                if probe["context"] == away:
                    key = (mode, step, probe["scene"])
                    retained[*key, "n"] += 1
                    retained[*key, "correct"] += probe["action"] == policy.OPPOSITE[away]

    require(set(runs) == set(product(SEEDS, ARMS)), "incomplete control panel")
    for seed in SEEDS:
        test = runs[seed, "local"]
        control = runs[seed, "frozen"]
        require(test["init"] == control["init"] and test["states"]["0"] == control["states"]["0"], "different initial budgets or outputs")
    acquired_and_retained = 0
    for seed in SEEDS:
        states = runs[seed, "local"]["states"]
        away = policy.OPPOSITE[contexts(seed)[0]]
        def success(at):
            row, = [r for r in states[str(at)] if r["scene"] == "pattern" and r["context"] == away]
            return row["action"] == policy.OPPOSITE[away]
        acquired_and_retained += success(96) and success(480)
    useful = counts["local", "return", "useful"]
    gate = (acquired_and_retained >= 5 and retained["local", "640", "pattern", "correct"] >= 5 and
            all(useful > counts[mode, "return", "useful"] for mode in ARMS[1:]) and
            10 * counts["local", "return", "wait"] <= len(SEEDS) * 160)
    return {"retention_gate":gate, "joint_retained":acquired_and_retained,
            "phases":[{"mode":m, "block":b, "outcome":o, "n":v} for (m,b,o),v in sorted(counts.items())],
            "retention":[{"mode":m, "step":s, "scene":c, "measure":k, "n":v} for (m,s,c,k),v in sorted(retained.items())]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    mode = parser.parse_args().mode
    if mode == "record":
        RESULTS.mkdir(exist_ok=True)
        require(not ARCHIVE.exists(), "record would replace an earlier result")
        bundle = measure()
        report = score(bundle)
        runner.save(ARCHIVE, bundle)
        runner.save(RESULTS / "summary.json", report)
    else:
        bundle = runner.load(ARCHIVE)
        report = score(bundle)
        require(report == runner.load(RESULTS / "summary.json"), "stored summary differs")
        if mode == "replay":
            require(measure() == bundle, "continuous history differs on replay")
    print(f"{len(bundle['records'])} histories, retention gate {report['retention_gate']}, retained {report['joint_retained']}/{len(SEEDS)}")


if __name__ == "__main__":
    main()
