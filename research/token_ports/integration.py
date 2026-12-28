"""Audit the gain by membrane-time experiment on isolated synthetic observations."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from math import isfinite
from pathlib import Path
import subprocess

from audit import require, rows, structures
from four import ARMS, audit
from placement import HERE, MODEL, measure


GRID = tuple(product((1, 1.5, 2), (20, 35, 55, 80)))
BASE = 2, 35
FRESH = range(15201, 15221)


def folder(root, series, key):
    return root / series / f"gain{key[0]}-tau{key[1]}"


def collect(root, series, keys, jobs):
    def run(key):
        path = folder(root, series, key)
        args = ["--four", "--integration", *map(str, key), series, "32", "50"]
        elapsed, peak = measure(path, args)
        (path / "resources.tsv").write_text(
            f"gain\ttau_ms\telapsed_s\tpeak_KiB\n{key[0]}\t{key[1]}\t{elapsed:.6f}\t{peak}\n")
        print(series, key, elapsed, peak, flush=True)

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(run, keys))


def compare(root, series, keys):
    dev = series == "development"
    seeds = range(15071, 15081) if dev else FRESH
    require(set((root / series).iterdir()) == {folder(root, series, k) for k in keys},
            "incomplete comparison")
    reference = folder(root, series, BASE)
    if dev:
        old = HERE / "appearance/development/scatter-0"
        for name in ("results.tsv", "edges.tsv"):
            require(list(rows(reference / name)) == list(rows(old / name)), "reference changed")
    old_ports, _ = structures(reference, seeds, ARMS, 32, 4)
    results = {}
    for key in keys:
        d = folder(root, series, key)
        resources, = rows(d / "resources.tsv")
        cost = float(resources["elapsed_s"])
        require((float(resources["gain"]), int(resources["tau_ms"])) == key and
                0 < cost and isfinite(cost) and int(resources["peak_KiB"]) > 0, "invalid metadata")
        ports, plans = structures(d, seeds, ARMS, 32, 4)
        require(ports == old_ports, "changed port assignments")
        counts = sum(len(batch) for tag, rounds in plans.items() if tag[2] == "paired"
                     for batch in rounds)
        per_graph = Counter()
        full = audit(d, series, (32, 50), net_score=per_graph)
        hits = per_graph.pop("single")
        score = sum(per_graph.values())
        print("result", series, *key, "points", score, "full", full, "zero", full-score,
              "hits", hits, "contacts", counts, flush=True)
        results[key] = score, hits, full, per_graph
    return results


def choose(scores):
    return max((k for k in GRID if k != BASE),
               key=lambda k: (scores[k][0], scores[k][1], -k[1], -k[0]))


def study(root, jobs=0):
    if jobs:
        collect(root, "development", GRID, jobs)
    best = choose(compare(root, "development", GRID))
    print("chosen", best, flush=True)
    if jobs:
        collect(root, "integration", (BASE, best), jobs)
    final = compare(root, "integration", (BASE, best))
    delta, gain = [final[best][j] - final[BASE][j] for j in range(2)]
    wins = sum(final[best][3][seed] > final[BASE][3][seed] for seed in FRESH)
    print("points", delta, "singles", gain, "wins", wins, "effect",
          delta >= 96 and gain > 0 and wins >= 15, "at least 70%", final[best][2] >= 672)
    resources = [next(rows(p)) for p in root.glob("*/*/resources.tsv")]
    require(len(resources) == len(GRID) + 2, "incomplete resources")
    print("elapsed_s sum", sum(float(r["elapsed_s"]) for r in resources),
          "peak_KiB", max(int(r["peak_KiB"]) for r in resources))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "integration")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    if args.run:
        require(args.jobs > 0, "positive parallelism required")
        args.run.mkdir(parents=True, exist_ok=False)
        subprocess.run(["cargo", "build", "--release", "--example", "token_binding", "--locked"],
                       cwd=MODEL, check=True)
    study(args.run or args.report, args.jobs if args.run else 0)


if __name__ == "__main__":
    main()
