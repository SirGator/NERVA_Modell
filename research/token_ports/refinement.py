"""Audit repeated contact updates and all four independent relabelings."""
from collections import defaultdict
from itertools import product
from math import isclose
from pathlib import Path
import argparse
import subprocess

from audit import require, rows
from local import CONTROLS, HERE, MODEL, CYCLE, layout, score, resources, compare, collect

DEV = range(15281, 15291)
TEST = range(15291, 15311)
CYCLES = (1, 4, 16)
GRID = tuple(f"{name}-{rate}-{n}" for n, rate, name in
             product(CYCLES, (2, 10, 40), ("raw", "centered", "matched")))


def trial(root, dev, choice, jobs):
    series = "development" if dev else "confirmation"
    extra = [] if dev else [choice]
    collect(root / series, DEV if dev else TEST, lambda seed: [
        "--four", "--local", "refinement", series, str(seed), *extra], jobs)


def report(root, choice=None):
    dev = choice is None
    path = root / ("development" if dev else "confirmation")
    seeds = DEV if dev else TEST
    arms = (*GRID, *(f"fixed-0-{n}" for n in CYCLES)) if dev else ("fixed", "uniform", *CONTROLS)
    cycles = {arm: int((choice or arm).split("-")[-1]) for arm in arms}
    _, edges = layout(path, seeds, arms)
    by_sign, cancelled = {}, 0
    for r in rows(path / "edges.tsv"):
        seed, swap, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        require(int(r["cycles"]) == cycles[arm], "wrong training length")
        require(int(r["cancelled"]) >= 0 and
                (arm.startswith("block-") or not int(r["cancelled"])), "unexpected arrival block")
        cancelled += int(r["cancelled"])
        weights = [float(v) for v in r["weights"].split(",") if v]
        ref = "fixed-0-1" if dev else "local"
        if arm not in ("base", "random", "independent"):
            require(edges[k] == edges[seed, swap, ref], "changed contact endpoints")
        group = defaultdict(list)
        mass = defaultdict(float)
        for (_, j, p), w in zip(edges[k], weights, strict=True):
            require(0 <= w <= .25, "weight outside cap")
            if arm.startswith("fixed"):
                require(w == 1.5 / 32, "changed reference weight")
            group[j, p].append(w)
            mass[j] += w
        require(max(mass.values(), default=0) <= 1.500001, "budget exceeded")
        by_sign[k] = group
    if not dev:
        for seed, swap in product(seeds, range(4)):
            ref = by_sign[seed, swap, "local"]
            for arm in ("uniform", "block-e", "block-i"):
                test = by_sign[seed, swap, arm]
                for key, w in ref.items():
                    if arm == "uniform":
                        require(len(set(test[key])) == 1 and
                                isclose(sum(w), sum(test[key]), abs_tol=1e-6), "wrong uniform mass")
                    else:
                        require(w == test[key], "block changed weights")
    result, _ = score(path, seeds, arms, CYCLE if dev else CYCLE[::-1], cycles)
    for arm in arms:
        print(arm, *result[arm][0])
    resources(path, seeds)
    if dev:
        best = max(GRID, key=lambda a: result[a][0])
        print("selected", best, flush=True)
        return best
    print("cancelled", cancelled)
    compare(result, "local", "fixed")
    local, uniform = (result[a] for a in ("local", "uniform"))
    gain = local[0][0] - uniform[0][0]
    wins = sum(local[1][seed][0] > uniform[1][seed][0] for seed in seeds)
    print("specific adjustment", gain, wins, gain >= 48 and wins >= 14)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement")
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
