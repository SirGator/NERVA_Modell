"""Replay the exact inverse reversal schedules with and without noncoincidence depression."""

from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from subprocess import check_output

from baby0.vm import require
from ndm0.host import execute
from neural_scaling import runner
from temporal_access.study import checksum

from ..reversal import study as base

LAB = base.native.LAB
HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
BINARY = LAB / "target/release/nerva-debian-goal-depression"
ARCHIVE = RESULTS / "observations.json.gz"
REFERENCE = base.RESULTS / "observations.json.gz"
MODES = ("free", "depression")


def sources():
    files = (REFERENCE, HERE / "PLAN.md", HERE / "Cargo.toml", HERE / "Cargo.lock",
             HERE / "src/main.rs", base.native.HERE / "src/main.rs",
             Path(base.native.__file__), Path(base.__file__))
    return {str(path.relative_to(LAB)): checksum(path) for path in files}


def cases():
    _, physical = base.canonical_triplet()
    for seed in base.SEEDS:
        jobs = base.paired_jobs(seed, physical)
        for arm, mode in product(base.ARMS, MODES):
            yield seed, arm, mode, {"depression": mode == "depression", "job": jobs[arm]}


def measure(case):
    seed, arm, mode, request = case
    result, resources = execute(request, 180, BINARY)
    require(result is not None, f"Native run failed {seed} {arm} {mode} {resources}")
    return {"seed": seed, "arm": arm, "mode": mode, "request": runner.digest(request), **result}


def run():
    binary = checksum(BINARY)
    versions = sources()
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(measure, cases()))
    require(binary == checksum(BINARY) and versions == sources(), "changed inputs")
    return {"records": records, "binary": binary, "sources": versions,
            "core": check_output(["git", "-C", LAB.parents[1] / "NERVA", "rev-parse", "HEAD"],
                                 text=True).strip(),
            "rustc": check_output(["rustc", "-V"], text=True).strip()}


if __name__ == "__main__":
    RESULTS.mkdir()
    bundle = run()
    runner.save(ARCHIVE, bundle)
    print(len(bundle["records"]), "continuous histories")
