"""Audit within-window competition at fixed birth time and training budget."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean
import subprocess

from audit import require, rows
from local import CONTROLS, HERE, MODEL, CYCLE, score, resources, compare, collect, layout
from refinement_maturation import lights

DEV = range(15511, 15521)
TEST = range(15521, 15541)
GRID = [f"{scope}-{d}" for scope, d in product(("out", "all"), (64, 32, 16, 8, 4, 2, 1))]
ARMS = "fixed", "shifted", *CONTROLS


def trial(root, dev, choice, jobs):
    series = "development" if dev else "confirmation"
    extra = [] if dev else [choice]
    collect(root / series, DEV if dev else TEST, lambda seed: [
        "--four", "--local", "refinement", "residual", series, str(seed), *extra], jobs)


def verify(path, seeds, arms, choice):
    ports, edges = layout(path, seeds, arms)
    weights, counts = {}, {}
    for r in rows(path / "edges.tsv"):
        seed, d, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        require(r["cycles"] == "16" and r["cancelled"] == "0", "trajectory mismatch")
        w = tuple(float(v) for v in r["weights"].split(",") if v)
        weights[k] = w
        mass, inhibitory = Counter(), []
        for (_, j, sign), v in zip(edges[k], w, strict=True):
            require(0 <= v <= .25, "weight cap")
            mass[j] += v
            if j in ports[seed][4:] and sign == "I":
                inhibitory.append(v)
        require(max(mass.values(), default=0) <= 1.500001, "budget exceeded")
        counts[k] = len(w), sum(v > 0 for v in w), len(inhibitory)/4, sum(inhibitory)/4
    for s, d in product(seeds, range(4)):
        ref = edges[s, d, "fixed"]
        for a in arms:
            k = s, d, a
            links = edges[k]
            if a in ("base", "random", "independent"):
                continue
            if a in ("block-e", "block-i"):
                require(weights[k] == weights[s, d, "local"], "block changed contact strengths")
            scope = choice if a in ("local", "shifted", "block-e", "block-i") else a
            for j in ports[s]:
                baseline = [e for e in ref if e[1] == j]
                group = [e for e in links if e[1] == j]
                require(baseline[:1] == group[:1], "first source changed")
                if scope.startswith("out-") and j in ports[s][:4]:
                    require(baseline == group, "unexpected change at input")
            counts[k] += (len(set(ref) & set(links)),)
    return counts


def report(root, dev, choice=None):
    seeds, arms, order = (DEV, ("fixed", *GRID), CYCLE) if dev else (TEST, ARMS, CYCLE[::-1])
    path = root / ("development" if dev else "confirmation")
    detail = verify(path, seeds, arms, choice)
    result, _ = score(path, seeds, arms, order, dict.fromkeys(arms, 16))
    by_light = lights(path)
    print("arm points full singles links active per-output-I/mass overlap full/missing/other for 190,235")
    for a in arms:
        split = [x[a, b] for x in by_light for b in (190, 235)]
        require(sum(split[:2]) == result[a][0][1], "full count")
        values = [detail[s, d, a] for s, d in product(seeds, range(4))]
        print(a, *result[a][0], *map(mean, zip(*values)), *split)
    resources(path, seeds)
    if dev:
        def rank(a):
            scope, d = a.split("-")
            return *result[a][0], int(d), scope == "out"
        best = max(GRID, key=rank)
        print("selected", best, flush=True)
        return best
    compare(result, "local", "fixed")
    selected = result["local"]
    for a in ("shifted", "block-i"):
        gain = selected[0][0] - result[a][0][0]
        wins = sum(selected[1][s][0] > result[a][1][s][0] for s in seeds)
        print(a, gain, wins, gain >= 48 and wins >= 14)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_residual")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    base = args.run or args.report
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        trial(base, True, None, args.jobs)
    selected = report(base, True)
    if args.run:
        trial(base, False, selected, args.jobs)
    report(base, False, selected)
