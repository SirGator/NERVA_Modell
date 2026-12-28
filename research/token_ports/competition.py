"""Intervene on pre-existing incoming contacts after holding local formation fixed."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import subprocess

from audit import require, rows
from four import ARMS, audit
from placement import HERE, MODEL, measure

FRESH = range(15221, 15241)
GRID = tuple(range(8))


def collect(root, series, masks, jobs):
    def run(mask):
        path = root / series / str(mask)
        elapsed, peak = measure(path, ["--four", "--competition", str(mask),
                                      (path/"blocked.tsv").resolve(), series, "32", "50"])
        (path/"resources.tsv").write_text(f"elapsed_s\tpeak_KiB\n{elapsed:.6f}\t{peak}\n")
        print(series, mask, elapsed, peak, flush=True)

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(run, masks))


def compare(root, series, masks):
    dev = series == "development"
    seeds = range(15071, 15081) if dev else FRESH
    reference = root / series / "0"
    if dev:
        old = HERE / "integration/development/gain2-tau35"
        for filename in ("edges.tsv", "results.tsv"):
            require(list(rows(reference/filename)) == list(rows(old/filename)), "unmodified run differs")
    native = {}
    scores = {}
    for mask in masks:
        path = root / series / str(mask)
        require(list(rows(path/"edges.tsv")) == list(rows(reference/"edges.tsv")), "changed formation")
        keys = set(product(seeds, range(4), ARMS))
        blocked, cancelled = 0, 0
        for r in rows(path/"blocked.tsv"):
            seed = int(r["seed"])
            keys.remove((seed, int(r["swap"]), r["arm"]))
            n = tuple(int(r[k]) for k in ("excitatory", "inhibitory", "ports"))
            require(min(n) >= 0 and n[2] >= 4 and native.setdefault(seed,n) == n,
                    "changed old contacts")
            count = sum(x for i, x in enumerate(n) if mask & (1 << i))
            arrivals = int(r["cancelled"])
            require(int(r["mask"]) == mask and int(r["blocked"]) == count and arrivals >= 0
                    and (count or arrivals == 0), "invalid intervention")
            blocked += count
            cancelled += arrivals
        require(not keys, "missing intervention")
        points = Counter()
        full = audit(path, series, (32, 50), net_score=points)
        hits = points.pop("single")
        score = sum(points.values())
        print("result", series, mask, score, full, full-score, hits, blocked, cancelled)
        scores[mask] = score, hits, full, points
    return scores


def choose(scores):
    return max(GRID[1:], key=lambda k: (scores[k][0], scores[k][1], -k.bit_count(), -k))


def study(root, jobs=0):
    if jobs:
        collect(root, "development", GRID, jobs)
    best = choose(compare(root, "development", GRID))
    print("chosen", best, flush=True)
    if jobs:
        collect(root, "competition", (0, best), jobs)
    scores = compare(root, "competition", (0, best))
    delta, gain = [scores[best][j]-scores[0][j] for j in range(2)]
    wins = sum(scores[best][3][seed] > scores[0][3][seed] for seed in FRESH)
    print("points", delta, "singles", gain, "wins", wins, "effect",
          delta >= 96 and gain > 0 and wins >= 15, "at least 70%", scores[best][2] >= 672)
    resources = [next(rows(p)) for p in root.glob("*/*/resources.tsv")]
    require(len(resources) == len(GRID) + 2, "wrong resource count")
    print("elapsed_s sum", sum(float(r["elapsed_s"]) for r in resources),
          "peak_KiB", max(int(r["peak_KiB"]) for r in resources))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--run", type=Path)
    source.add_argument("--report", type=Path, default=HERE / "competition")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    if args.run:
        require(args.jobs > 0, "positive parallelism required")
        args.run.mkdir(parents=True, exist_ok=False)
        subprocess.run(["cargo", "build", "--release", "--example", "token_binding", "--locked"],
                       cwd=MODEL, check=True)
    study(args.run or args.report, args.jobs if args.run else 0)
