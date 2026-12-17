"""Identical 48/48/24 motor and sensor exposures under four acquisition conditions."""

from concurrent.futures import ThreadPoolExecutor
from itertools import chain
from pathlib import Path
from subprocess import check_output

from baby0.vm import require
from ndm0.host import execute
from neural_scaling import runner
from temporal_access.study import checksum

from ..depression_late import capture as late

LAB = late.original.LAB
HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
BINARY = LAB / "target/release/nerva-debian-goal-phase"
ARCHIVE = RESULTS / "observations.json.gz"
MODES = ("reference", "strong", "separated", "frozen")
ARMS = ("late", "chronological")


def sources():
    files = (late.ARCHIVE, Path(late.__file__), HERE / "PLAN.md", HERE / "Cargo.toml",
             HERE / "Cargo.lock", HERE / "src/main.rs", Path(__file__))
    return late.sources() | {str(p.relative_to(LAB)): checksum(p) for p in files}


def cases():
    stable = (case for case in late.original.cases() if case[1] == "chronological")
    for seed, arm, old_mode, request in chain(late.cases(), stable):
        if old_mode != "depression":
            continue
        for mode in MODES:
            job = {**request["job"], "learning": mode != "frozen"}
            yield seed, arm, mode, {"mode": mode, "job": job}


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
