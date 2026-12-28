"""Measure transient release selectively at newly formed processing synapses."""
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean
import argparse
import subprocess

from audit import require, rows
from local import HERE, MODEL, collect, layout
from refinement_order_light import audit_weights, score, compare

DEV = range(22321, 22331)
TEST = range(22331, 22371)
SITES = ("input", "output", "excitation", "all")
TIMES = (4, 8, 12, 16, 24, 32)
GRID = [f"{s}-{ms}" for s, ms in product(SITES, TIMES)]


def plans(chosen):
    arms = ["static"]
    if chosen is None:
        return arms + GRID
    require(chosen in GRID, "invalid selected location")
    for plan in GRID:
        if plan.split("-")[1] == chosen.split("-")[1]:
            arms.append(plan)
        if plan == chosen:
            arms.extend(["train-only", "test-only", "random"])
    return arms


def mass(path, seeds, arms, chosen=None):
    ports, edges = layout(path, seeds, arms)
    audit_weights(path, chosen, ports, edges)
    weights = {}
    groups = {a: [[], []] for a in arms}
    for r in rows(path / "edges.tsv"):
        key = s, d, arm = int(r["seed"]), int(r["swap"]), r["arm"]
        weights[key] = r["weights"]
        sums = Counter()
        for (_, j, sign), val in zip(edges[key], map(float, r["weights"].split(",")), strict=True):
            sums[j, sign] += val
        for k, j in enumerate(ports[s]):
            groups[arm][k//4].append((sums[j, "E"], sums[j, "I"]))
        if arm == "random":
            require([(j,p) for _,j,p in edges[key]] == [(j,p) for _,j,p in edges[s,d,"static"]], "random polarity")
        else:
            require(edges[key] == edges[s,d,"static"], "formation differs")
    if chosen:
        for s, d in product(seeds, range(4)):
            for a,b in (("train-only",chosen),("test-only","static")):
                require(weights[s,d,a] == weights[s,d,b], "switch changed weights")
    for a in groups:
        for name, pair in zip(("input", "output"), groups[a]):
            print(a, name, "mean E I", *(round(mean(x),5) for x in zip(*pair)),
                  "saturated", sum(e+i > 1.499 for e,i in pair), "/", len(pair))


def report(path, choice=None):
    seeds = TEST if choice else DEV
    arms = plans(choice)
    mass(path, seeds, arms, choice)
    totals, full = score(path, seeds, arms, choice)
    if choice is None:
        best = max(GRID, key=totals.get)
        print("selected", best)
        return best
    compare(full, seeds, arms, choice)


def run_phase(folder, jobs, chosen=None):
    extra = [] if not chosen else [chosen]
    collect(folder, TEST if chosen else DEV, lambda seed: [
        "--four", "--local", "refinement", "variety", "formed", str(seed), *extra], jobs, compact=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_formed")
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
