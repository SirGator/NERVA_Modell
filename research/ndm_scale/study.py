"""Single-process size ramp. Never start multiple large resident graphs."""

import argparse
import csv
import gzip
import os
import platform
import subprocess
from itertools import product
from pathlib import Path

from ndm0 import host
from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
CORE = LAB.parents[1] / "NERVA"
BINARY = LAB / "target/release/examples/ndm_scale"
SIZES = (256, 1024, 4096, 16384, 65536)
NETWORKS = (86101, 86102)
WORLDS = (8611, 8612)
MEMORY_MIB = 5566
TIMEOUT = 180
REFERENCE = LAB / "ndm0/results/seconds.csv.gz"


def check(ok, why):
    if not ok:
        raise ValueError(why)


def name(j):
    return f"{j['n']}-{j['seed']}-{j['family']}-{j['arm']}"


def design(stage):
    jobs = []
    if stage == "ladder":
        jobs.append({"n": 256, "seed": 85101, "family": 8511, "arm": "base"})
    for n in SIZES:
        first = {"n": n, "seed": NETWORKS[0], "family": WORLDS[0], "arm": "base"}
        if stage in ("ladder", "repeat"):
            jobs.append(first)
        if stage == "controls":
            jobs.extend(
                dict(first, seed=s, family=f)
                for s, f in product(NETWORKS, WORLDS)
                if (s, f) != (NETWORKS[0], WORLDS[0])
            )
            arms = ["frozen"]
            if n != SIZES[-1]:
                arms.append("fraction")
            if n != SIZES[0]:
                arms.extend(("fixed", "density", "low", "high", "split", "repeat"))
            jobs.extend(dict(first, arm=a) for a in arms)
    return {name(j): j for j in jobs}


def check_anchor(data):
    with gzip.open(REFERENCE, "rt") as source:
        expected = next(
            row
            for row in csv.DictReader(source)
            if row["seed"] == "85101"
            and row["family"] == "8511"
            and row["arm"] == "static"
            and row["sec"] == "1"
        )
    ticks = data["ticks"]
    actual = {
        "hash": data["first_second"],
        "active": len({i for t in ticks for _, i in t["spikes"]}),
        "spikes": sum(len(t["spikes"]) for t in ticks),
        "changes": sum(t["changes"] for t in ticks),
        "limited": sum(t["limited"] for t in ticks),
        "edges": data["anatomy"]["s"],
        "actions": "".join("-" if t["issued"] is None else str(t["issued"]) for t in ticks),
    }
    check(
        all(str(v) == expected[k] for k, v in actual.items()),
        f"LR-0085 first second mismatch {actual}",
    )


def manifest(stage, jobs):
    files = [
        Path(__file__),
        HERE / "PLAN.md",
        LAB / "examples/ndm_scale.rs",
        LAB / "examples/ndm0/senses.rs",
        LAB / "ndm0/host.py",
        LAB / "neural_scaling/runner.py",
        LAB / "temporal_access/study.py",
        REFERENCE,
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    return {
        "stage": stage,
        "jobs": jobs,
        "binary": checksum(BINARY),
        "revisions": {
            r: subprocess.check_output(
                ["git", "-C", CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "sources": {str(f.relative_to(CORE.parent)): checksum(f) for f in files},
        "compiler": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "python": platform.python_version(),
        "backend": "CPU",
        "workers": 1,
        "address_limit_mib": MEMORY_MIB,
        "wall_limit_s": TIMEOUT,
        "build": "cargo build --offline --locked --jobs 2 --release --example ndm_scale",
    }


def get(root, stage, job):
    record = lab.load(root / stage / (name(job) + ".json.gz"))
    check(record["job"] == job, "request mismatch")
    if record.get("data") is not None:
        check(
            record["data"]["job"] == job and record["sha"] == lab.digest(record["data"]),
            "bad raw digest",
        )
    else:
        check(record["cost"].get("reason"), "missing status")
    return record


def run(root, stage):
    folder = root / stage
    folder.mkdir(parents=True, exist_ok=False)
    host.ADDRESS_MIB = MEMORY_MIB
    os.nice(10)
    jobs = design(stage)
    config = manifest(stage, jobs)
    lab.save(folder / "manifest.json.gz", config)
    failures = {}
    last = None
    for key, job in jobs.items():
        check(checksum(BINARY) == config["binary"], "changed binary")
        reason = None
        if (
            stage == "ladder"
            and last
            and (last.get("reason") or last["peak_kib"] * 4 >= MEMORY_MIB * 1024)
        ):
            reason = "previous size failed or 4x resident estimate over budget"
        if stage != "ladder":
            first = dict(job, arm="base", seed=NETWORKS[0], family=WORLDS[0])
            if get(root, "ladder", first)["cost"].get("reason"):
                reason = "unsuccessful ladder"
        result = None
        if reason:
            cost = {"reason": reason}
        else:
            try:
                result, cost = host.execute(job, TIMEOUT, binary=BINARY)
            except (OSError, ValueError, TypeError, RuntimeError) as err:
                cost = {"reason": "process", "error": repr(err)}
        if result is None:
            failures[key] = cost
            record = {"job": job, "data": None, "cost": cost}
        else:
            data = result["data"]
            cost.update(result["times"])
            record = {"job": job, "data": data, "cost": cost, "sha": lab.digest(data)}
        lab.save(folder / (key + ".json.gz"), record)
        print(key, cost, flush=True)
        if job["seed"] == 85101:
            check(result is not None, "failed anchor")
            check_anchor(result["data"])
        if stage == "repeat":
            check(
                record.get("sha") == get(root, "ladder", job).get("sha"), "non-deterministic replay"
            )
        last = cost
    lab.save(folder / "failures.json", failures)
    print(stage, len(jobs), "planned", len(failures), "failed or skipped", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("stage", choices=("ladder", "controls", "repeat"))
    args = p.parse_args()
    run(args.raw, args.stage)
