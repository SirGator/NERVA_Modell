"""Paired physical interventions. Rust alone advances the tissue."""

import argparse
import platform
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from aesm_paths.study import CORE, LAB, checksum, run
from neural_scaling import runner as lab

HERE = Path(__file__).resolve().parent


def design():
    for series, nets, patterns in (
        ("one", range(80121, 80129), range(80321, 80325)),
        ("two", range(80221, 80229), range(80421, 80425)),
    ):
        for seed, family, control, trained in product(
            nets, patterns, ("ab", "aa", "frozen", "random"), (0, 1)
        ):
            ports = random.Random(family).sample(range(256), 64)
            order = (
                random.Random(seed * 100000 + family).sample(range(2048), 2048)
                if control == "random"
                else []
            )
            yield (
                f"{series}-{seed}-{family}-{control}-{trained}",
                {
                    "seed": seed,
                    "ports": ports,
                    "boosted": bool(trained),
                    "again": control == "aa",
                    "plastic": control != "frozen",
                    "random_order": order,
                },
            )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    args.folder.mkdir(parents=True)
    lab.BIN = LAB / "target/release/examples/recall_switch"
    jobs = list(design())
    files = [
        HERE / "study.py",
        HERE / "PLAN.md",
        HERE / "analyze.py",
        HERE / "verify.sh",
        LAB / "separation/analysis.py",
        LAB / "neural_scaling/fit_models.py",
        LAB / "aesm_paths/analyze.py",
        LAB / "examples/recall_switch.rs",
        LAB / "examples/aesm/graph.rs",
        LAB / "aesm_paths/study.py",
        LAB / "temporal_access/study.py",
        LAB / "neural_scaling/runner.py",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    metadata = {
        "commits": {
            r: subprocess.check_output(
                ["git", "-C", CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "source": {str(f.relative_to(CORE.parent)): checksum(f) for f in files},
        "version": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "binary": checksum(lab.BIN),
        "backend": "CPU",
        "numpy": np.__version__,
        "python": platform.python_version(),
        "build": "cargo build --offline --locked --release --jobs 3 --example recall_switch",
        "jobs": dict(jobs),
        "workers": args.workers,
        "wall_limit_s": 90,
        "address_limit_mib": 2048,
    }
    lab.save(args.folder / "manifest.json.gz", metadata)
    with ThreadPoolExecutor(args.workers) as pool:
        costs = dict(pool.map(lambda spec: run(args.folder, spec), jobs))
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(args.folder / "failures.json", failed)
    print(len(costs), "runs", len(failed), "failures")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
