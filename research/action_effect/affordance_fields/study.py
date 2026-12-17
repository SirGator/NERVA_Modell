"""Anatomically paired local-versus-broad feedback in the four-action room."""

import argparse
from collections import Counter
from csv import DictReader
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from statistics import median

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from ..affordance_policy import study as base


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = range(94621, 94629)
MODES = ("field", "field_global", "field_raw", "uniform")


def measure(binary):
    start, tonic, transitions = base.load_fixture()
    paths = (binary, base.CORPUS, base.STATE_TABLE, Path(base.__file__), Path(__file__), HERE / "PLAN.md")
    source = {p.name: checksum(p) for p in paths}
    with ThreadPoolExecutor(max_workers=4) as pool:
        histories = list(pool.map(lambda item: base.history(*item, start, tonic, transitions, binary), product(SEEDS, MODES)))
    require({p.name: checksum(p) for p in paths} == source, "experiment dependencies drifted")
    return {"sources": source, "histories": histories}


def score(bundle):
    start, _, transitions = base.load_fixture()
    with base.STATE_TABLE.open(newline="") as records:
        states = {row["screen"]: row["state"].split("/") for row in DictReader(records)}
    totals = {mode: Counter() for mode in MODES}
    per_seed = {}
    inventories = {}
    for history in bundle["histories"]:
        mode, seed, rows = (history[k] for k in ("mode", "seed", "rows"))
        require((seed, mode) not in per_seed and len(rows) == base.HORIZON, "missing or duplicate run")
        if mode != "uniform":
            require(inventories.setdefault(seed, history["init"]) == history["init"], "different native budgets")
        path = [start]
        waits = 0
        for step, row in enumerate(rows, 1):
            action = row["action"]
            previous = path[-1]
            outcome, pulses = (previous, []) if action == "wait" else transitions[previous, action]
            require(row["step"] == step and row["before"] == previous and row["after"] == outcome and row["input_count"] == len(pulses),
                    "physical transition oracle diverged")
            waits += action == "wait"
            path.append(outcome)
        pages = [states[image] for image in set(path) if len(states[image]) == 3]
        result = {"states":len(set(path)), "pages":len(pages), "waits":waits,
                  "documents":len({tuple(page[:2]) for page in pages}),
                  "moved":sum(a != b for a,b in zip(path, path[1:]))}
        totals[mode].update(result)
        per_seed[seed, mode] = result
    require(set(per_seed) == set(product(SEEDS, MODES)), "unmatched starts")
    controls = ("field_global", "uniform")
    deltas = {arm: [per_seed[seed,"field"]["states"] - per_seed[seed,arm]["states"] for seed in SEEDS] for arm in controls}
    wins = sum(all(per_seed[seed,"field"]["states"] > per_seed[seed,arm]["states"] for arm in controls) for seed in SEEDS)
    physical = all(totals["field"]["moved"] > totals[arm]["moved"] for arm in controls)
    passed = physical and wins >= 5 and all(median(diffs) >= 2 for diffs in deltas.values())
    return {"passed": passed, "effect_gate": physical, "wins": wins, "totals": totals,
            "median_delta": {k:median(v) for k,v in deltas.items()},
            "runs": [{"seed":seed, "mode":mode, **run} for (seed,mode),run in per_seed.items()]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    parser.add_argument("--binary", type=Path)
    opts = parser.parse_args()
    if opts.mode == "record":
        require(opts.binary is not None, "explicit validated binary required")
        RESULTS.mkdir(exist_ok=True)
        require(not ARCHIVE.exists(), "record would replace an earlier result")
        bundle = measure(opts.binary.resolve())
        result = score(bundle)
        runner.save(ARCHIVE, bundle)
        runner.save(RESULTS / "summary.json", result)
    else:
        bundle = runner.load(ARCHIVE)
        result = score(bundle)
        require(result == runner.load(RESULTS / "summary.json"), "stored summary differs")
        if opts.mode == "replay":
            require(opts.binary is not None, "explicit validated binary required")
            require(measure(opts.binary.resolve()) == bundle, "continuous history differs on replay")
    print(result["passed"], result["effect_gate"], result["wins"], result["totals"])


if __name__ == "__main__":
    main()
