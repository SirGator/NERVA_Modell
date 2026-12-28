"""Reproduce the two short-term transmission factors in the four-label test."""
import argparse
from itertools import product
from pathlib import Path
import subprocess

from audit import require, rows
from local import HERE, MODEL, collect, layout
from refinement_order_light import audit_weights, score, compare

DEV = range(22271, 22281)
TEST = range(22281, 22321)
STATIC = [f"gain-{i}" for i in range(20, 14, -1)]
DYNAMIC = [f"tau-{i}" for i in (4, 6, 8, 10, 12, 16, 24)]


def plans(choice):
    if choice is None:
        return STATIC + DYNAMIC
    tau, gain = choice
    require(tau in DYNAMIC and gain in STATIC, "unknown recovery or static gain")
    return list(dict.fromkeys((STATIC[0], gain, tau, "train-only", "test-only", "random")))


def contacts(path, seeds, arms, chosen):
    ports, edges = layout(path, seeds, arms)
    audit_weights(path, chosen, ports, edges)
    weights = {(int(r["seed"]), int(r["swap"]), r["arm"]): r["weights"] for r in rows(path / "edges.tsv")}
    if chosen:
        for s, d in product(seeds, range(4)):
            for a, b in ((chosen, "train-only"), (STATIC[0], "test-only")):
                k, l = (s, d, a), (s, d, b)
                require(edges[k] == edges[l] and weights[k] == weights[l], "switch changed learned parameters")
            reference, random = edges[s, d, chosen], edges[s, d, "random"]
            require([(j, p) for i, j, p in reference] == [(j, p) for i, j, p in random], "unmatched random")


def report(path, choice=None):
    seeds = TEST if choice else DEV
    arms = plans(choice)
    chosen = choice[0] if choice else None
    contacts(path, seeds, arms, chosen)
    totals, full = score(path, seeds, arms, chosen)
    if not choice:
        best = (max(DYNAMIC, key=totals.get), max(STATIC, key=totals.get))
        print("selected", *best)
        return best
    compare(full, seeds, arms, chosen)


def run_phase(folder, jobs, choice):
    extra = [] if not choice else [x.split("-")[1] for x in choice]
    collect(folder, TEST if choice else DEV, lambda seed: [
        "--four", "--local", "refinement", "variety", "release", str(seed), *extra], jobs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_release")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    choice = None
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
    for phase in ("development", "confirmation"):
        folder = (args.run or args.report) / phase
        if args.run:
            run_phase(folder, args.jobs, choice)
        choice = report(folder, choice)
