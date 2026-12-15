"""Prespecified starts and study arms. Outcomes never enter the scheduler."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from neural_scaling import runner as lab
from temporal_access.study import checksum

from . import host

ARMS = ("joint", "frozen", "shuffle", "uncapped", "static", "quiet")
SERIES = {
    "one": (range(85101, 85105), range(8511, 8514)),
    "two": (range(85201, 85205), range(8521, 8524)),
}
LONG = {"ten": 600, "hour": 3600, "day": 86400}
STAGES = ("pilot", *SERIES, *LONG)


def design(stage):
    if stage == "pilot":
        seeds, families, arms = [85000], [8500], ["joint"]
    elif stage in LONG:
        seeds, families, arms = [85301], [8531], ["joint"]
    else:
        seeds, families = SERIES[stage]
        arms = ARMS
    return {
        f"{seed}-{family}-{arm}": {
            "seed": seed,
            "family": family,
            "seconds": LONG.get(stage, 60),
            "arm": arm,
        }
        for seed, family, arm in product(seeds, families, arms)
    }


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def get(folder, name, job):
    record = lab.load(folder / (name + ".json.gz"))
    check(record["job"] == job, name + " configuration")
    check(not record["cost"].get("reason") and record["cost"]["exit"] == 0, name + " process")
    result = record["result"]
    check(all(result[k] == v for k, v in job.items()), name + " returned parameters")
    check(lab.digest(result) == record["output_sha"], name + " checksum")
    return record


def launch(folder, stage, workers, limit):
    jobs = design(stage)
    root = folder / stage
    root.mkdir(exist_ok=False, parents=True)
    metadata = host.metadata(workers, limit)
    lab.save(root / "manifest.json.gz", dict(metadata, stage=stage, jobs=jobs))
    with ThreadPoolExecutor(workers) as pool:
        costs = dict(pool.map(lambda spec: host.run(root, spec, limit), jobs.items()))
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    if checksum(host.BIN) != metadata["binary"]:
        failed["host"] = {"reason": "executable changed during measurement"}
    lab.save(root / "failures.json", failed)
    print(stage, len(costs), "runs", len(failed), "failures", flush=True)
    if failed:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--workers", type=int, default=12, choices=range(1, 17))
    parser.add_argument("--limit", type=int, help="wall limit per native process in seconds")
    args = parser.parse_args()
    limit = args.limit if args.limit is not None else (900 if args.stage in LONG else 180)
    if limit <= 0:
        parser.error("non-positive time allowance")
    launch(args.folder, args.stage, args.workers, limit)


if __name__ == "__main__":
    main()
