"""Compare presynaptic rankings at equal target budgets and unchanged exposure."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import subprocess

from audit import require, rows, structures
from four import ARMS, audit
from placement import HERE, MODEL, measure

BASE = "covariance"
ALTERNATIVES = ("correlation", "weighted")


def collect(root, series, methods, jobs):
    def run(method):
        directory = root / series / method
        elapsed, peak = measure(directory, ["--four", "--ranking", method, series, "32", "50"])
        (directory / "resources.tsv").write_text(f"elapsed_s\tpeak_KiB\n{elapsed:.6f}\t{peak}\n")
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(run, methods))


def controls(directory):
    return [r for r in rows(directory / "results.tsv") if r["arm"] in ("base", "random")]


def compare(root, series, methods):
    dev = series == "development"
    seeds = range(15071, 15081) if dev else range(15181, 15201)
    require(set(p.name for p in (root / series).iterdir()) == set(methods), "incomplete comparison")
    summary = {}
    reference = root / series / BASE
    if dev:
        old = HERE / "appearance/development/scatter-0"
        for name in ("results.tsv", "edges.tsv"):
            require(list(rows(reference / name)) == list(rows(old / name)), "original ranking changed")
    old_contacts = structures(reference, seeds, ARMS, 32, 4)
    unchanged = controls(reference)
    for method in methods:
        d = root / series / method
        require(structures(d, seeds, ARMS, 32, 4) == old_contacts, "receiver, port or budget changed")
        require(controls(d) == unchanged, "frozen or matched random trajectory changed")
        graph = Counter()
        full = audit(d, series, (32, 50), net_score=graph)
        hits = graph.pop("single")
        score = sum(graph.values())
        print("result", series, method, "points", score, "full", full, "zero", full-score,
              "hits", hits, flush=True)
        summary[method] = score, hits, full, graph
    return summary


def study(root, jobs=0):
    methods = (BASE, *ALTERNATIVES)
    if jobs:
        collect(root, "development", methods, jobs)
    scores = compare(root, "development", methods)
    winner = max(ALTERNATIVES, key=lambda x: scores[x][:2])
    print("chosen", winner, flush=True)
    if jobs:
        collect(root, "correlation", (BASE, winner), jobs)
    final = compare(root, "correlation", (BASE, winner))
    delta, gain = [final[winner][j]-final[BASE][j] for j in range(2)]
    wins = sum(final[winner][3][seed] > final[BASE][3][seed] for seed in range(15181, 15201))
    print("points", delta, "singles", gain, "wins", wins, "effect", delta >= 96 and gain > 0 and wins >= 15,
          "at least 70%", final[winner][2] >= 672)
    records = [next(rows(p)) for p in root.glob("*/*/resources.tsv")]
    require(len(records) == 5, "incomplete resources")
    print("elapsed_s sum", sum(float(r["elapsed_s"]) for r in records),
          "peak_KiB", max(int(r["peak_KiB"]) for r in records))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "correlation")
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
