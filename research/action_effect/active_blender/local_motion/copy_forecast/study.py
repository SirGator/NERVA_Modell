"""Interventions alter acquisition contacts or the copied cohort only. No scoring here."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
from pathlib import Path
from subprocess import check_output
from time import monotonic

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from . import corpus

ARMS = ("learned", "frozen", "mixed", "crossed", "disconnected", "passive")
ARCHIVE = corpus.RESULTS / "traces.json.gz"


def sources():
    files = [corpus.WARM, corpus.TEST, Path(__file__), Path(corpus.__file__)]
    files += [corpus.HERE / n for n in ("PLAN.md", "Cargo.toml", "Cargo.lock", "src/main.rs", "../native/src/graph.rs")]
    return {str(p.resolve().relative_to(corpus.HERE.parent)): checksum(p) for p in files}


def cohort(seed):
    exposure, panel = runner.load(corpus.WARM), runner.load(corpus.TEST)
    require(exposure["sources"] == panel["sources"] == corpus.SOURCES and
            exposure["sensor"] == corpus.SENSOR, "input sources changed")
    warm = [r for r in exposure["rows"] if r["seed"] == seed]
    probes = [r for r in panel["rows"] if r.get("seed", seed) == seed]
    require([r["step"] for r in warm] == list(range(1, 17)) and len(probes) == 96, "invalid split")
    require(all(r["motor"] == (r["step"] + corpus.SEEDS.index(seed)) % 2 and
                r["hardware"] == 113 + r["motor"] for r in warm), "unconfirmed acquisition")
    training = {r[k] for r in warm for k in ("before_sha256", "after_sha256")}
    withheld = {r[k] for r in probes if r["split"] == "holdout" for k in ("before_sha256", "after_sha256")}
    require(len(training) == 2 and training.isdisjoint(withheld), "repeated training RGB in held-out bank")
    return warm, probes


def request(seed, arm):
    warm, probes = cohort(seed)

    def inputs(row):
        return {key: row[key] for key in ("before", "after", "motor")}

    training = []
    for i, row in enumerate(warm):
        pair = inputs(row)
        if arm == "passive":
            pair["motor"] = None
        elif arm == "crossed" or (arm == "mixed" and (i // 2) % 2 == 1):
            pair["motor"] ^= 1
        training.append(pair)
    return {"learning": arm != "frozen", "linked": arm != "disconnected",
            "training": training, "probes": [inputs(r) for r in probes]}


def native(binary, case):
    start = monotonic()
    seed, arm = case
    job = request(seed, arm)
    result = json.loads(check_output([binary], input=runner.encode(job), timeout=300))
    print(seed, arm, f"{monotonic() - start:.2f} s", flush=True)
    return {"seed": seed, "arm": arm, "input": runner.digest(job), "trace": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "replay"))
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    require(ARCHIVE.exists() == (args.command == "replay"), "preserve previous measurement")
    binary = args.binary.resolve(strict=True)
    version = {"binary": checksum(binary), "sources": sources(),
               "core": check_output(["git", "rev-parse", "HEAD"], cwd=corpus.HERE.parents[5] / "NERVA", text=True).strip()}
    with ThreadPoolExecutor(max_workers=3) as pool:
        cases = product(corpus.SEEDS, ARMS)
        sessions = list(pool.map(lambda case: native(binary, case), cases))
    require(version["binary"] == checksum(binary) and version["sources"] == sources(), "changed inputs")
    if args.command == "record":
        runner.save(ARCHIVE, {**version, "sessions": sessions})
    else:
        stored = runner.load(ARCHIVE)
        require(stored["sources"] == version["sources"] and stored["sessions"] == sessions,
                "different native activity or local changes")
        print("all native forecasts, observation deliveries, synaptic updates and final weights reproduced")


if __name__ == "__main__":
    main()
