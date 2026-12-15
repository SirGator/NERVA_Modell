"""Two independent native processes. No estimates or labels in the graph job."""

import argparse
import csv
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fixed_vision import study as origin
from fixed_vision.analysis import require
from fixed_vision.effects import rows
from neural_scaling import runner as lab
from temporal_access.study import checksum

from .design import HERE, RESULTS, designs

BINARY = origin.LAB / "target/release/examples/relay_scaling"
FORECAST = RESULTS / "predictions.csv"
BASE = origin.HERE / "results/load/sessions.csv.gz"


def projections():
    lab.BIN = origin.BINARY
    prior = {r["id"]: r for r in rows(BASE)}
    currents = {}
    for s in origin.design(True):
        if (s["dose"], s["layout"], s["arm"]) != (3, "relay", "frozen"):
            continue
        job, _ = origin.request(s)
        outcome, cost = lab.execute(job)
        require(not cost.get("reason"), str(cost))
        ref = prior[s["id"]]
        require(
            lab.digest(job) == ref["request_sha"] and lab.digest(outcome) == ref["output_sha"],
            "source mismatch",
        )
        vectors = outcome["currents"]
        require(lab.digest(vectors) == ref["currents"], "different currents")
        currents[s["seed"], s["family"]] = [vectors[k] for k in (0, 1, 2, 3, 6, 7)]
    require(len(currents) == 36, "missing source")
    return currents


def sessions():
    for item in designs():
        for seed in range(79011, 79017):
            for family in range(81, 87):
                yield dict(
                    **item,
                    seed=seed,
                    family=family,
                    id=f"{item['n']}-{item['relay']}-{seed}-{family}",
                )


def manifest(workers):
    core = origin.CORE
    sources = [
        HERE / "PLAN.md",
        FORECAST,
        BASE,
        *HERE.glob("*.py"),
        origin.LAB / "examples/relay_scaling.rs",
        origin.LAB / "examples/fixed_vision.rs",
        origin.LAB / "examples/fixed_vision/layout.rs",
        origin.LAB / "Cargo.lock",
        origin.LAB / "Cargo.toml",
        origin.HERE / "analysis.py",
        origin.HERE / "study.py",
        origin.HERE / "effects.py",
        origin.OLD,
        origin.FRESH,
        origin.LAB / "neural_scaling/runner.py",
        origin.LAB / "neural_scaling/fit_models.py",
        origin.LAB / "selectivity/tables.py",
        core / "Cargo.toml",
        *(core / "src").rglob("*.rs"),
    ]
    return {
        "binary": checksum(BINARY),
        "projection": checksum(origin.BINARY),
        "workers": workers,
        "commits": {
            r: subprocess.check_output(
                ["git", "-C", core.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "build": "cargo build --offline --locked --release --example fixed_vision --example relay_scaling",
        "python": platform.python_version(),
        "cpu": platform.machine(),
        "backend": "CPU",
        "timeout_s": 90,
        "limit_mib": 2048,
        "source": {str(f.relative_to(core.parent)): checksum(f) for f in sources},
    }


def run(folder, workers):
    folder.mkdir(exist_ok=False, parents=True)
    with FORECAST.open() as file:
        expected = [{k: str(v) for k, v in row.items()} for row in designs()]
        require(list(csv.DictReader(file)) == expected, "forecast changed")
    lab.save(folder / "manifest.json.gz", manifest(workers))
    currents = projections()
    lab.BIN = BINARY

    def trial(s):
        job = {
            "seed": s["seed"],
            "integration": s["integration"],
            "relay": s["relay"],
            "currents": currents[s["seed"], s["family"]],
        }
        try:
            result, cost = lab.execute(job)
        except (ValueError, RuntimeError, OSError) as exc:
            result, cost = None, {"reason": "host", "error": repr(exc)}
        lab.save(
            folder / (s["id"] + ".json.gz"),
            {
                "spec": s,
                "result": result,
                "request_sha": lab.digest(job),
                "output_sha": lab.digest(result),
                "current_sha": lab.digest(job["currents"]),
                "cost": cost,
            },
        )
        return s["id"], cost

    with ThreadPoolExecutor(workers) as pool:
        outcomes = list(pool.map(trial, sessions()))
    failures = {k: v for k, v in outcomes if v.get("reason")}
    lab.save(folder / "failures.json", failures)
    print(len(outcomes), "sessions", len(failures), "failures")
    require(not failures, "incomplete")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=5)
    opts = p.parse_args()
    run(opts.folder, opts.workers)
