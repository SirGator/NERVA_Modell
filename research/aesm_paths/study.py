"""Paired physical stimuli. All branches and development execute in Rust."""
import argparse
import platform
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
CORE = LAB.parents[1] / "NERVA"


def design():
    for series, nets, patterns in (("one", range(2301, 2307), range(201, 204)),
                                   ("two", range(2401, 2407), range(211, 214))):
        for seed, source, radius, delay, refill in product(
            nets, patterns, (None, 0.9, 2.4), (False, True), (None, 29)
        ):
            ports = random.Random(source).sample(range(128), 32)
            name = f"{series}-{seed}-{source}-{radius or 0}-{int(delay)}-{refill or 0}"
            yield name, dict(seed=seed, ports=ports, radius=radius, delay=delay, refill=refill)


def births():
    for series, nets, patterns in (("one", range(2501, 2507), range(221, 224)),
                                   ("two", range(2601, 2607), range(231, 234))):
        for seed, source in product(nets, patterns):
            ports = random.Random(source).sample(range(128), 32)
            for starter, maximum in ((0.4, 1.0), (0.4, 1.5), (0.8, 1.5), (1.4, 1.5)):
                name = f"{series}-{seed}-{source}-{starter}-{maximum}"
                yield name, dict(seed=seed, ports=ports, starter=starter, maximum=maximum)


def run(folder, spec):
    name, job = spec
    try:
        result, usage = lab.execute(job)
        record = dict(job=job, result=result, output_sha=lab.digest(result), cost=usage)
    except (OSError, ValueError, TypeError, RuntimeError) as exc:
        usage = {"reason": "host", "error": repr(exc)}
        record = dict(job=job, cost=usage)
    lab.save(folder / (name + ".json.gz"), record)
    return name, usage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--birth", action="store_true")
    args = parser.parse_args()
    example = "aesm_birth" if args.birth else "aesm_paths"
    jobs = list(births() if args.birth else design())
    args.folder.mkdir(parents=True)
    lab.BIN = LAB / "target/release/examples" / example
    sources = [Path(__file__).resolve(), HERE / ("BIRTH.md" if args.birth else "PLAN.md"), LAB / f"examples/{example}.rs",
               LAB / "examples/aesm/graph.rs", LAB / "examples/aesm_paths/protocol.rs",
               LAB / "neural_scaling/runner.py",
               LAB / "Cargo.toml", LAB / "Cargo.lock", CORE / "Cargo.toml", *(CORE / "src").rglob("*.rs")]
    metadata = dict(
        commits={r: subprocess.check_output(["git", "-C", CORE.parent / r, "rev-parse", "HEAD"],
                                           text=True).strip() for r in lab.REPOS},
        source={str(f.relative_to(CORE.parent)): checksum(f) for f in sources},
        version=subprocess.check_output(["rustc", "-V"], text=True).strip(),
        binary=checksum(lab.BIN), backend="CPU", python=platform.python_version(),
        build=f"cargo build --offline --locked --release --example {example}",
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
