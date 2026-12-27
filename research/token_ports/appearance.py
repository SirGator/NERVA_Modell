"""Cross training image variation with time between pairs on an unchanged sensory graph."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import argparse
import subprocess

from audit import require, rows
from four import audit
from placement import HERE, MODEL, measure

SHAPES = ("line", "scatter", "full", "dim")
GRID = tuple(product(SHAPES, (0, 50, 200)))
BASE = GRID[0]


def folder(root, series, key):
    if series == "development" and key == BASE:
        return HERE / "strength" / series / "32-1500"
    return root / series / f"{key[0]}-{key[1]}"


def validate(root, series, keys):
    expected = {folder(root, series, k) for k in keys if series != "development" or k != BASE}
    require(set((root / series).iterdir()) == expected, "missing or extra trial")
    summary = {}
    ports = {}
    for key in keys:
        d = folder(root, series, key)
        for row in rows(d / "edges.tsv"):
            require(ports.setdefault(row["seed"], row["ports"]) == row["ports"], "port selection changed")
        graph = Counter()
        print("trial", series, *key)
        all_four = audit(d, series, (32, 50), net_score=graph, train_gap_ms=key[1])
        singles = graph.pop("single")
        value = sum(graph.values())
        print("result", series, *key, "points", value, "full", all_four, "zero", all_four-value,
              "hits", singles, "train_ms", 64*98+63*key[1])
        summary[key] = value, singles, graph
    return summary


def collect(root, series, keys, jobs):
    def run(key):
        d = folder(root, series, key)
        t, peak = measure(d, ["--four", "--appearance", key[0], str(key[1]), series, "32", "50"])
        (d / "resources.tsv").write_text(f"elapsed_s\tpeak_KiB\n{t:.6f}\t{peak}\n")
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(run, keys))


def study(root, jobs=0):
    if jobs:
        collect(root, "development", GRID[1:], jobs)
    scores = validate(root, "development", GRID)
    winner = min(GRID, key=lambda k: (-scores[k][0], -scores[k][1], k[1], SHAPES.index(k[0])))
    print("chosen", winner, flush=True)
    keys = tuple(dict.fromkeys((BASE, (winner[0], 0), ("line", winner[1]), winner)))
    if jobs:
        collect(root, "appearance", keys, jobs)
    final = validate(root, "appearance", keys)
    delta, gain = [final[winner][j] - final[BASE][j] for j in range(2)]
    wins = sum(final[winner][2][seed] > final[BASE][2][seed] for seed in range(15161, 15181))
    print("points", delta, "singles", gain, "wins", wins,
          "effect", delta >= 96 and gain > 0 and wins >= 15)
    records = [next(rows(p)) for p in root.glob("*/*/resources.tsv")]
    require(len(records) == len(GRID) - 1 + len(keys), "incomplete resources")
    print("elapsed_s sum", sum(float(r["elapsed_s"]) for r in records),
          "peak_KiB", max(int(r["peak_KiB"]) for r in records))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "appearance")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    if args.run:
        require(args.jobs > 0, "positive parallelism required")
        args.run.mkdir(parents=True, exist_ok=False)
        subprocess.run(["cargo", "build", "--release", "--example", "token_binding", "--locked"],
                       cwd=MODEL, check=True)
    study(args.run or args.report, args.jobs if args.run else 0)


if __name__ == "__main__":
    main()
