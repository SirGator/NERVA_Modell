"""Recompute the live-window homeostasis study for the four sensory outputs."""
from collections import Counter
from itertools import product
from math import isclose
from pathlib import Path
import argparse
import subprocess

from audit import require, rows
from local import CONTROLS, HERE, MODEL, CYCLE, layout, score, resources, compare, collect

DEV = range(15311, 15321)
TEST = range(15321, 15341)
GRID = tuple(f"{name}-{rate}" for rate, name in
             product((3, 15), ("half", "paired", "high", "low-set", "high-set")))


def trial(root, dev, choice, jobs):
    series = "development" if dev else "confirmation"
    extra = [] if dev else [choice]
    collect(root / series, DEV if dev else TEST, lambda seed: [
        "--four", "--local", "refinement", "current", series, str(seed), *extra], jobs)


def report(root, choice=None):
    dev = choice is None
    path = root / ("development" if dev else "confirmation")
    seeds = DEV if dev else TEST
    arms = ("fixed", *GRID) if dev else ("fixed", "mean", "off", *CONTROLS)
    _, edges = layout(path, seeds, arms)
    data = {}
    for r in rows(path / "edges.tsv"):
        seed, swap, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        require(r["cycles"] == "16" and r["cancelled"] == "0", "timing or cancelled arrival")
        if arm not in ("base", "independent", "random"):
            require(edges[k] == edges[seed, swap, "fixed"], "topology change")
        mass = Counter()
        for (_, j, _), w in zip(edges[k], [float(v) for v in r["weights"].split(",") if v], strict=True):
            require(0 <= w <= .25, "weight outside cap")
            mass[j] += w
        require(max(mass.values(), default=0) <= 1.500001, "budget exceeded")
        currents = tuple(map(float, r["currents"].split(",")))
        require(len(currents) == 4 and all(abs(v) * 0.035 <= 0.500001 for v in currents), "illegal current")
        if arm in ("fixed", "off"):
            require(not any(currents), "current did not return to zero")
        data[k] = r["weights"], currents
    if not dev:
        for seed, swap in product(seeds, range(4)):
            w, c = data[seed, swap, "local"]
            for arm in ("mean", "off", "block-e", "block-i"):
                other, b = data[seed, swap, arm]
                require(other == w, "different weights")
                if arm.startswith("block-"):
                    require(b == c, "changed current")
                if arm == "mean":
                    require(all(isclose(x, sum(c)/4, abs_tol=0.000002) for x in b), "unmatched mean")
    result, _ = score(path, seeds, arms, CYCLE[::-1], dict.fromkeys(arms, 16))
    missing, other = Counter(), Counter()
    for r in rows(path / "results.tsv"):
        target = (int(r["class"]) + int(r["swap"])) % 4
        missing[r["arm"]] += int(r["spikes" + str(target)]) == 0
        other[r["arm"]] += sum(int(r["spikes" + str(i)]) > 0 for i in range(4) if i != target)
    print("arm points full singles missing extra-active")
    for arm in arms:
        print(arm, *result[arm][0], missing[arm], other[arm])
    resources(path, seeds)
    if dev:
        best = max(GRID, key=lambda a: result[a][0])
        print("selected", best, flush=True)
        return best
    compare(result, "local", "fixed")
    local, uniform = (result[a] for a in ("local", "mean"))
    gain = local[0][0] - uniform[0][0]
    wins = sum(local[1][seed][0] > uniform[1][seed][0] for seed in seeds)
    print("specific current", gain, wins, gain >= 48 and wins >= 14)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_current")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    root = args.run or args.report
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        trial(root, True, None, args.jobs)
    best = report(root)
    if args.run:
        trial(root, False, best, args.jobs)
    report(root, best)


if __name__ == "__main__":
    main()
