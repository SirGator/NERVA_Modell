"""Balanced histories. No access to experiment outcomes during a run."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from ndm0 import host
from neural_scaling import runner
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BIN = LAB / "target/release/examples/ndm1"
ARMS = ("joint", "adapt", "frozen", "random", "base", "blind", "short", "early")


def design():
    for series, seed, family, arm in product((1, 2), range(1, 5), range(1, 4), ARMS):
        yield {
            "seed": 86000 + 100 * series + seed,
            "family": 8600 + 10 * series + family,
            "arm": arm,
        }


def measure(job):
    try:
        result, usage = host.execute(job, 240, BIN)
    except (OSError, ValueError, TypeError, RuntimeError) as exc:
        result, usage = None, {"reason": "host", "error": repr(exc)}
    return {"job": job, "cost": usage, "result": result, "sha": runner.digest(result)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=8, choices=range(1, 13))
    args = parser.parse_args()
    root = args.folder
    root.mkdir(exist_ok=False, parents=True)
    metadata = host.metadata(args.workers, 240)
    metadata.update(
        build="cargo build --offline --locked --release --example ndm1",
        binary=checksum(BIN),
    )
    for f in [
        LAB / "examples/ndm1.rs",
        *(LAB / "examples/ndm1").glob("*.rs"),
        HERE / "PLAN.md",
        Path(__file__),
    ]:
        metadata["source"][str(f.relative_to(host.CORE.parent))] = checksum(f)
    metadata["jobs"] = jobs = list(design())
    runner.save(root / "manifest.json.gz", metadata)
    with (
        ThreadPoolExecutor(args.workers) as pool,
        (root / "progress.jsonl").open("xb") as file,
    ):
        for record in pool.map(measure, jobs):
            file.write(runner.encode(record) + b"\n")
            file.flush()
    import json

    records = [
        json.loads(row) for row in (root / "progress.jsonl").read_bytes().splitlines()
    ]
    runner.save(root / "trials.json.gz", records)
    failures = [r["job"] for r in records if r["cost"].get("reason")]
    if checksum(BIN) != metadata["binary"] or failures:
        raise RuntimeError(("check binary and trials", failures))
    print(len(records), "closed-loop histories")


if __name__ == "__main__":
    main()
