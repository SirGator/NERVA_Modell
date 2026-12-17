"""Probe a simultaneous distant sensory change using fixed native motor tissue."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from ..adaptive_motor import study as motor


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = range(94201, 94209)
ARMS = ("control", "distant")


def measure():
    base, tonic = motor.stimuli()
    source = base["pattern", "a", "b"][1]
    nuisance = [[time, address - 240] for time, address in source]
    require(len(nuisance) == 6 and all(0 <= addr < 384 for _, addr in nuisance), "invalid perturbation")
    old_addresses = {a for _, pulses in base.values() for _, a in pulses}
    require(not old_addresses.intersection(a for _, a in nuisance), "perturbation overlapped the real event")
    data = {"control": base, "distant": {
        key: (tonic_pulses, sorted([*pulses, *nuisance]))
        for key, (tonic_pulses, pulses) in base.items()
    }}
    files = (motor.BINARY, motor.CORPUS, motor.DETAILS, Path(motor.__file__), Path(__file__), HERE / "PLAN.md")

    def hashes():
        return {str(p.relative_to(HERE.parents[2])): checksum(p) for p in files}

    source_versions = hashes()
    def run(case):
        seed, arm = case
        return {"arm": arm, **motor.measure((seed, "local"), data[arm], tonic)}

    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(run, product(SEEDS, ARMS)))
    require(source_versions == hashes(), "changed experiment sources")
    return {"sources":source_versions, "nuisance":nuisance, "records": records}


def score(bundle):
    counts = Counter()
    sessions = {}
    for history in bundle["records"]:
        seed, arm = history["seed"], history["arm"]
        sessions[seed, arm] = history
        for step in history["acquisition"]:
            if step["context"] == step["physical_action"]:
                counts[arm, "training", "ineffective"] += 1
                counts[arm, "training", "apparent_effect"] += bool(step["receipt"]["observations"])
        for trial in history["post"]:
            key = arm, trial["scene"]
            counts[*key, "n"] += 1
            counts[*key, "correct"] += trial["action"] == motor.OPPOSITE[trial["context"]]
            counts[*key, "wait"] += trial["action"] == "wait"
            counts[*key, "brake_ineffective"] += bool(trial["brakes"][trial["context"]])
            counts[*key, "brake_useful"] += bool(trial["brakes"][motor.OPPOSITE[trial["context"]]])
    require(set(sessions) == set(product(SEEDS, ARMS)), "incomplete paired histories")
    for seed in SEEDS:
        matched = [sessions[seed, arm] for arm in ARMS]
        require(matched[0]["init"] == matched[1]["init"] and matched[0]["pre"] == matched[1]["pre"], "different starting histories")
        order = lambda run: [(s["block"], s["context"], s["physical_action"]) for s in run["acquisition"]]
        require(order(matched[0]) == order(matched[1]), "different physical action order")
    delta = {scene: counts["control", scene, "correct"] - counts["distant", scene, "correct"] for scene in motor.BACKGROUNDS}
    gate = (all(counts["control", scene, "correct"] >= 12 for scene in delta) and
            10 * counts["distant", "training", "apparent_effect"] >= 9 * counts["distant", "training", "ineffective"] and
            max(delta.values()) >= 4)
    return {"distraction_gate": gate, "difference": delta, "rows":[
        {"arm": a, "scene": s, "measure": metric, "count": n}
        for (a, s, metric), n in sorted(counts.items())
    ]}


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
    print(f"{len(bundle['records'])} histories, distraction gate {report['distraction_gate']}, {report['difference']}")


if __name__ == "__main__":
    main()
