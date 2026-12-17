"""Budget-paired observation scope under authentic and spatially shifted feedback."""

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
SEEDS = range(94301, 94309)
MODES = ("field", "field_global", "field_raw")
DISPLACEMENTS = {"control": 0, "distant": 240, "near": 6}


def measure():
    primary, tonic = motor.stimuli()
    sample = primary["pattern", "a", "b"][1]
    existing = {a for _, pulses in primary.values() for _, a in pulses}
    data = {}
    nuisance = {}
    for arm, displacement in DISPLACEMENTS.items():
        extra = [[time, address - displacement] for time, address in sample] if displacement else []
        require(all(0 <= addr < 384 and addr not in existing for _, addr in extra), "overlapping shifted pulse addresses")
        nuisance[arm] = extra
        data[arm] = {key: (t, sorted([*pulses, *extra])) for key, (t, pulses) in primary.items()}
    components = (motor.BINARY, motor.CORPUS, motor.DETAILS, Path(motor.__file__), Path(__file__), HERE / "PLAN.md",
                  *(HERE.parent / "adaptive_motor/src").glob("*.rs"))

    def sources():
        return {str(path.relative_to(HERE.parents[2])): checksum(path) for path in components}

    initial = sources()

    def run(case):
        seed, mode, condition = case
        return {"condition": condition, **motor.measure((seed, mode), data[condition], tonic)}

    with ThreadPoolExecutor(max_workers=4) as pool:
        histories = list(pool.map(run, product(SEEDS, MODES, DISPLACEMENTS)))
    require(sources() == initial, "experiment source changed")
    return {"sources": initial, "nuisance": nuisance, "histories": histories}


def summarize(bundle):
    counts = Counter()
    runs = {}
    seeds = set(SEEDS)
    for history in bundle["histories"]:
        seed, mode, condition = (history[k] for k in ("seed", "mode", "condition"))
        require((seed, mode, condition) not in runs, "repeated design cell")
        runs[seed, mode, condition] = history
        for row in history["acquisition"]:
            kind = "noneffect" if row["context"] == row["physical_action"] else "effect"
            seen = set(tile for _, tile in row["receipt"]["tile_observations"])
            counts[mode, condition, "training", kind] += 1
            for tile in seen:
                counts[mode, condition, "training", f"{kind}_tile_{tile}"] += 1
        for trial in history["post"]:
            scene, context, chosen = (trial[k] for k in ("scene", "context", "action"))
            counts[mode, condition, scene, "n"] += 1
            counts[mode, condition, scene, "useful"] += chosen == motor.OPPOSITE[context]
            counts[mode, condition, scene, "wait"] += chosen == "wait"
            counts[mode, condition, scene, "brake_ineffective"] += trial["brakes"][context] > 0
            counts[mode, condition, scene, "brake_useful"] += trial["brakes"][motor.OPPOSITE[context]] > 0
    require(set(runs) == set(product(seeds, MODES, DISPLACEMENTS)), "incomplete paired histories")
    for seed, mode, condition in runs:
        reference = runs[seed, "field", "control"]
        candidate = runs[seed, mode, condition]
        require(reference["init"] == candidate["init"] and reference["pre"] == candidate["pre"], "different capacity or initial proposals")
        keys = ("block", "context", "physical_action")
        require(all(all(a[k] == b[k] for k in keys) for a, b in zip(reference["acquisition"], candidate["acquisition"], strict=True)),
                "unmatched executed interaction")
    passed = all(counts["field", "control", scene, "useful"] >= 12 and counts["field", "distant", scene, "useful"] >= 12
                 and counts["field", "distant", scene, "useful"] >= counts["field_global", "distant", scene, "useful"] + 4
                 for scene in motor.BACKGROUNDS)
    return {"passed": passed, "rows": [
        {"mode": m, "condition": c, "scene": s, "measure": k, "count": n}
        for (m, c, s, k), n in sorted(counts.items())
    ]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("record", "replay", "verify", "legacy"))
    operation = cli.parse_args().mode
    if operation == "legacy":
        old = runner.load(motor.ARCHIVE)
        require(motor.record()["histories"] == old["histories"], "historical numerical histories differ")
        print("60 historical adaptive-motor histories remain exact")
        return
    if operation == "record":
        RESULTS.mkdir(exist_ok=True)
        require(not ARCHIVE.exists(), "record would replace an earlier result")
        bundle = measure()
        report = summarize(bundle)
        runner.save(ARCHIVE, bundle)
        runner.save(RESULTS / "summary.json", report)
    else:
        bundle = runner.load(ARCHIVE)
        report = summarize(bundle)
        require(report == runner.load(RESULTS / "summary.json"), "stored summary differs")
        if operation == "replay":
            require(measure() == bundle, "continuous history differs on replay")
    print(f"{len(bundle['histories'])} histories, scoped feedback gate {report['passed']}")


if __name__ == "__main__":
    main()
