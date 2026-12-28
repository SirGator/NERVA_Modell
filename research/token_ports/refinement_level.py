"""Recompute the selection of a level coefficient and the independent changes."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import subprocess

from audit import require
from local import CONTROLS, HERE, MODEL, CYCLE, collect, layout, resources, score
from refinement_maturation import lights
from refinement_variety import validate

DEV = range(22021, 22031)
TEST = range(22031, 22051)
GRID = [0, 256, 64, 32, 16, 8, 4, 2, 1]
ARMS = ("repeated", "repeated-level", "fixed", *CONTROLS)


def calculate(path, seeds, arms, cycle):
    plans = dict.fromkeys(arms, 16)
    validate(path, seeds, plans, lambda a: "local" if a in ("block-e", "block-i") else a)
    _, edges = layout(path, seeds, arms)
    tables, _ = score(path, seeds, arms, cycle, plans)
    by_light = lights(path)
    counts, totals = Counter(), Counter()
    for (s, d, arm), formed in edges.items():
        counts[arm, s] += sum(p == "I" for i, j, p in formed)
        totals[arm, s] += len(formed)
    print("arm points full single I formed full/quiet/competing at 190,235")
    for a in arms:
        split = [x[a, b] for x in by_light for b in (190, 235)]
        require(sum(split[:2]) == tables[a][0][1], "complete count")
        print(a, *tables[a][0], sum(counts[a, s] for s in seeds),
              sum(totals[a, s] for s in seeds), *split)
    resources(path, seeds)
    return tables, counts, totals


def select(root, jobs=None):
    path = root / "development"
    if jobs:
        collect(path, DEV, lambda seed: [
            "--four", "--local", "refinement", "variety", "level", str(seed)], jobs)
    tables, _, _ = calculate(path, DEV, [f"d{d}" for d in GRID], CYCLE)
    pick = max(GRID[1:], key=lambda d: (*tables[f"d{d}"][0], d))
    print("selected divisor", pick, flush=True)
    return pick


def confirm(root, chosen, jobs=None):
    path = root / "confirmation"
    if jobs:
        collect(path, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", "level", str(seed), str(chosen)], jobs)
    t, counts, totals = calculate(path, TEST, ARMS, CYCLE[::-1])
    points, full, single = t["local"][0]
    gain = points - t["fixed"][0][0]
    wins = sum(t["local"][1][s][0] > t["fixed"][1][s][0] for s in TEST)
    margins = [full - t[a][0][1] for a in ("base", "random", "independent")]
    fewer = sum(counts["local", s] < counts["fixed", s] for s in TEST)
    matched = all(totals["local", s] == totals["fixed", s] for s in TEST)
    print("practice", gain, wins, gain >= 48 and wins >= 14 and single >= t["fixed"][0][2],
          "fewer I", fewer, fewer >= 14 and matched,
          "quality", full >= 816 and min(margins) >= 240, "margins", *margins)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_level")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
    base = args.run or args.report
    jobs = args.jobs if args.run else None
    confirm(base, select(base, jobs), jobs)
