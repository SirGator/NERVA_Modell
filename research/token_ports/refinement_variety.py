"""Audit matched contact formation under variable light and mask distributions."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean
import subprocess

from audit import require, rows
from local import CONTROLS, HERE, MODEL, CYCLE, layout, score, resources, compare, collect
from refinement_maturation import lights

TEST = range(15441, 15461)
PLANS = "fixed", "old-varied", "mid", "mid-varied", "narrow", "narrow-varied", "wide", "local"
ARMS = {**{a + "-16": 16 for a in PLANS}, **dict.fromkeys((*PLANS, *CONTROLS), 32)}


def validate(path, seeds, arms, reference=lambda name: "fixed"):
    ports, edges = layout(path, seeds, arms)
    stats, saved = {}, {}
    for r in rows(path / "edges.tsv"):
        seed, swap, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        require(int(r["cycles"]) == arms[arm] and int(r["cancelled"]) == 0, "timing")
        weights = tuple(float(v) for v in r["weights"].split(",") if v)
        masses, strength = Counter(), Counter()
        for (src, j, sign), v in zip(edges[k], weights, strict=True):
            require(0 <= v <= .25, "weight cap")
            masses[j] += v
            if j in ports[seed][4:]:
                strength[sign] += v/4
        require(max(masses.values(), default=0) <= 1.500001, "total budget")
        stats[k] = strength["E"], strength["I"], sum(w == 0 for w in weights)
        saved[k] = weights
    for s, d in product(seeds, range(4)):
        for arm in arms:
            if arm not in ("base", "random", "independent"):
                require(edges[s, d, arm] == edges[s, d, reference(arm)], "changed sources")
        for arm in ("block-e", "block-i") if "local" in arms else ():
            require(saved[s, d, arm] == saved[s, d, "local"], "intervention affected training")
    return stats


def summarize(path, seeds, arms, reference=lambda name: "fixed"):
    stats = validate(path, seeds, arms, reference)
    result, _ = score(path, seeds, arms, CYCLE[::-1], arms)
    by_light = lights(path)
    print("arm points full singles output-E/I zero complete/missing/other for 190,235")
    for a in arms:
        moments = [round(mean(v), 4) for v in zip(*(stats[s, d, a] for s, d in product(seeds, range(4))))]
        split = [x[a, b] for x in by_light for b in (190, 235)]
        require(sum(split[:2]) == result[a][0][1], "complete count")
        print(a, *result[a][0], *moments, *split)
    resources(path, seeds)
    return result


def report(path):
    result = summarize(path, TEST, ARMS)
    compare(result, "local", "fixed")
    for arm in ("narrow-varied", "wide"):
        gain = result["local"][0][0] - result[arm][0][0]
        wins = sum(result["local"][1][s][0] > result[arm][1][s][0] for s in TEST)
        print("local", arm, gain, wins, gain >= 48 and wins >= 14)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_variety")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", str(seed)], args.jobs)
    report(args.run or args.report)


if __name__ == "__main__":
    main()
