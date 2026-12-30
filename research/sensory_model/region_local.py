"""Spatial controls for amplifying a decaying trace during the pause only."""

import json
import subprocess
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from sensory_organization.trials import digest, read, write

from .region_delay import compare
from .region_joint import ROOT, audit

ARCHIVE = ROOT / "results/region-local.json.gz"
SEEDS = range(32800, 32824)
COUNTS = {
    "same": [0] * 4,
    "slow": [64] * 4,
    "local": [0, 64, 0, 0],
    "distant": [0, 0, 0, 64],
    "dispersed": [16] * 4,
}
CASES = tuple(product(SEEDS, COUNTS))


def generate(binary, workers):
    def one(spec):
        seed, name = spec
        return json.loads(subprocess.check_output([binary, str(seed), "15", name, "true", "parts"]))

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(one, CASES))


def measure(record):
    if (
        record["arm"] != 15
        or record["learn"] is not True
        or record["blocked"] != 0
        or record["slow_cells"] != COUNTS[record["pause"]]
    ):
        raise ValueError("wrong regional intervention")
    result = audit(record)
    if any(len(t["parts"]) != 4 or t["parts"][1] != t["receiver"] for t in record["trials"]):
        raise ValueError("inconsistent readout")
    for p in range(4):
        trials = [t | {"receiver": t["parts"][p]} for t in record["trials"]]
        scores = audit(record | {"trials": trials})
        for delay in (16, 80):
            result[f"part{p + 1}_{delay}"] = scores[f"context_{delay}"]
    for delay in (16, 80):
        result[f"all_{delay}"] = sum(result[f"part{i}_{delay}"] for i in range(1, 5)) / 4
    return result


def summarize(records):
    if [(r["seed"], r["pause"]) for r in records] != list(CASES):
        raise ValueError("unexpected follow-up cohort")
    metrics = []
    for r in records:
        pre = (
            r["changed"],
            [(t["row"], t["right"], t["gap_ms"], t["immediate"], t["copies"]) for t in r["trials"]],
        )
        if r["pause"] == "same":
            source = pre
        if pre != source:
            raise ValueError("unmatched history before pause")
        metrics.append(measure(r))
    result = {
        "digest": digest(records),
        "conditions": list(COUNTS),
        "means": {},
        "local_minus_dispersed": {},
    }
    draws = np.random.default_rng(32800).integers(len(SEEDS), size=(100000, len(SEEDS)))
    for k in metrics[0]:
        vals = np.array([v[k] for v in metrics]).reshape(len(SEEDS), len(COUNTS)).T
        result["means"][k] = vals.mean(axis=1).tolist()
        if k.startswith(("part", "all", "motor_", "different_")):
            result["local_minus_dispersed"][k] = compare(vals, 2, 4, draws)
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.binary:
        rows = generate(args.binary, args.workers)
        summary = summarize(rows)
        write(args.archive, rows)
    else:
        summary = summarize(read(args.archive))
    print(json.dumps(summary, indent=2, allow_nan=False))
