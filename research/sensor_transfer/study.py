"""Generate the predeclared LR-0087 calibration and replication histories."""

import argparse
import os
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from ndm0 import host
from ndm_scale.audit import spike_log
from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
CORE = LAB.parents[1] / "NERVA"
BIN = LAB / "target/release/examples/sensor_transfer"
REF = LAB / "ndm_scale/results/raw.json.gz"
SEEDS = {
    "pilot": [(87101, 8711), (87102, 8712)],
    "replication": list(product((87201, 87202, 87203), (8721, 8722))),
}
LIMIT = 90
MEM = 1600
WORKERS = 2


def check(condition, message):
    if not condition:
        raise ValueError(message)


def arms():
    for g, shuffled in product((1, 2, 4, 8), (False, True)):
        yield "strong", g, shuffled, False
    yield "plain", 1, False, False
    yield "carry", 1, True, False
    for layout, frozen in product(("base", "carry"), (False, True)):
        yield layout, 1, False, frozen
    yield "strong", 1, False, True


def tag(j):
    suffix = "-shuffled" if j["shuffled"] else ("-frozen" if j["frozen"] else "")
    return f"{j['layout']}-{j['g']}{suffix}"


def design(stage):
    jobs = {}
    if stage == "pilot":
        jobs["anchor"] = {
            "seed": 86101,
            "family": 8611,
            "layout": "base",
            "g": 1,
            "shuffled": False,
            "frozen": False,
        }
    for seed, family in SEEDS[stage]:
        for layout, g, shuffled, frozen in arms():
            j = {
                "seed": seed,
                "family": family,
                "layout": layout,
                "g": g,
                "shuffled": shuffled,
                "frozen": frozen,
            }
            jobs[f"{seed}-{family}-{tag(j)}"] = j
    return jobs


def anchor(d):
    old = lab.load(REF)["16384-86101-8611-base"]
    check(
        d["layout_hash"] == old["anatomy"]["layout_hash"] and d["ports"] == old["ports"],
        "LR86 routing",
    )
    check(d["first_second"] == old["first_second"], "LR86 digest")
    for section in ("ticks", "probes"):
        for t, b in zip(d[section], old[section]):
            check(all(t[f] == b[f] for f in b if f != "spike_mass"), "LR86 trial")
    spike_log(dict(d, job=dict(d["job"], n=d["n"])))


def manifest(stage, jobs):
    source = [
        Path(__file__),
        HERE / "PLAN.md",
        HERE / "wiring.rs",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        LAB / "examples/ndm0/senses.rs",
        LAB / "examples/sensor_transfer.rs",
        LAB / "ndm0/host.py",
        LAB / "ndm_scale/audit.py",
        LAB / "neural_scaling/runner.py",
        LAB / "temporal_access/study.py",
        REF,
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    return {
        "stage": stage,
        "jobs": jobs,
        "binary": checksum(BIN),
        "heads": {
            r: subprocess.check_output(
                ["git", "-C", CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "sources": {str(f.relative_to(CORE.parent)): checksum(f) for f in source},
        "backend": "CPU",
        "os": platform.system(),
        "python": platform.python_version(),
        "rust": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "workers": WORKERS,
        "address_limit_mib": MEM,
        "time_limit_s": LIMIT,
        "build": "cargo build --offline --locked --release --example sensor_transfer --jobs 2",
    }


def run(folder, stage):
    host.ADDRESS_MIB = MEM
    os.nice(10)
    path = folder / stage
    path.mkdir(exist_ok=False, parents=True)
    jobs = design(stage)
    config = manifest(stage, jobs)
    if stage == "replication":
        previous = lab.load(folder / "pilot" / "manifest.json.gz")
        check(
            previous["binary"] == config["binary"]
            and not lab.load(folder / "pilot" / "failures.json"),
            "pilot status",
        )
    lab.save(path / "manifest.json.gz", config)

    def launch(item):
        key, j = item
        check(checksum(BIN) == config["binary"], "changed binary")
        try:
            result, cost = host.execute(j, LIMIT, binary=BIN)
        except (OSError, ValueError, TypeError, RuntimeError) as err:
            result, cost = None, {"reason": "host", "error": repr(err)}
        data = None
        if result is not None:
            data = result["data"]
            cost.update(result["times"])
            check(data["job"] == j, "request mismatch")
        rec = {"job": j, "data": data, "sha": lab.digest(data), "cost": cost}
        lab.save(path / (key + ".json.gz"), rec)
        print(key, cost, flush=True)
        return key, rec

    if stage == "pilot":
        _, rec = launch(("anchor", jobs.pop("anchor")))
        check(rec["data"] is not None, "failed anchor")
        anchor(rec["data"])
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        failures = {k: r["cost"] for k, r in pool.map(launch, jobs.items()) if r["data"] is None}
    lab.save(path / "failures.json", failures)
    check(not failures, "incomplete stage")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("stage", choices=SEEDS)
    args = p.parse_args()
    run(args.folder, args.stage)
