"""A full paired, crossed design. The experiment receives physical parameters only."""
import argparse
import platform
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from aesm_paths.study import CORE, LAB, checksum, run
from neural_scaling import runner as lab

HERE = Path(__file__).resolve().parent
ARMS = {
    # birth fan-in, weight, radius, spiking required, wiring, capacity
    "weak": (1, 0.4, 0.9, True, True, 96),
    "strong": (1, 1.4, 0.9, True, True, 96),
    "same": (1, 1.2, 0.9, True, True, 96),
    "active": (3, 0.4, 0.9, True, True, 96),
    "near": (3, 0.4, 0.9, False, True, 96),
    "narrow": (3, 0.4, 0.45, True, True, 96),
    "static": (3, 0.4, 0.9, True, False, 96),
    "weak64": (1, 0.4, 0.9, True, True, 64),
    "active64": (3, 0.4, 0.9, True, True, 64),
}


def design():
    for series, nets, patterns in (("one", range(78101, 78107), range(78301, 78304)),
                                   ("two", range(78201, 78207), range(78401, 78404))):
        for seed, source in product(nets, patterns):
            ports = random.Random(source).sample(range(128), 32)
            for name, (count, weight, radius, active, wiring, capacity) in ARMS.items():
                yield f"{series}-{seed}-{source}-{name}", dict(
                    seed=seed, ports=ports, weight=weight, wiring=wiring,
                    birth=dict(count=count, radius=radius, active_only=active),
                    budget=dict(initial=capacity, capacity=capacity, refill=48 if capacity == 96 else 29))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    args.folder.mkdir(parents=True)
    lab.BIN = LAB / "target/release/examples/child_integration"
    jobs = list(design())
    files = [HERE / "study.py", HERE / "PLAN.md", HERE / "FOLLOWUP.md", LAB / "examples/child_integration.rs",
             LAB / "examples/aesm/graph.rs", LAB / "examples/aesm_paths/protocol.rs",
             LAB / "aesm_paths/study.py", LAB / "temporal_access/study.py",
             LAB / "neural_scaling/runner.py", LAB / "Cargo.toml", LAB / "Cargo.lock",
             CORE / "Cargo.toml", *(CORE / "src").rglob("*.rs")]
    metadata = dict(
        commits={r: subprocess.check_output(["git", "-C", CORE.parent / r, "rev-parse", "HEAD"],
                                           text=True).strip() for r in lab.REPOS},
        source={str(f.relative_to(CORE.parent)): checksum(f) for f in files},
        version=subprocess.check_output(["rustc", "-V"], text=True).strip(),
        binary=checksum(lab.BIN), backend="CPU", python=platform.python_version(),
        build="cargo build --offline --locked --release --jobs 3 --example child_integration",
        jobs=dict(jobs), workers=args.workers, wall_limit_s=90, address_limit_mib=2048,
    )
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
