"""Follow old and new contact groups for 64 rounds of paired practice."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean
import subprocess

from audit import require, rows
from local import CONTROLS, HERE, MODEL, CYCLE, layout, score, resources, compare, collect
from refinement_maturation import by_target, lights

TEST = range(15421, 15441)
PLANS = "fixed", "deferred-full", "deferred-half", "deferred-zero", "full", "half", "local"
STEPS = 16, 32, 64


def label(plan, step):
    return plan if step == 64 else f"{plan}-{step}"


ARMS = {label(plan, step): (plan, step) for plan, step in product(PLANS, STEPS)}
ARMS.update({arm: (arm, 64) for arm in CONTROLS})


def validate(path, seeds):
    ports, edges = layout(path, seeds, ARMS)
    stats, counts, saved = {}, {}, {}
    for r in rows(path / "edges.tsv"):
        seed, swap, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        plan, step = ARMS[arm]
        n = 1 if plan in ("fixed", "base") else 4
        factor = (1 if plan in ("fixed", "deferred-full", "full", "base")
                  else .5 if plan.endswith("half") else 0.)
        require(int(r["cycles"]) == step and int(r["cancelled"]) == 0, "timing")
        require(float(r["later_factor"]) == factor, "initial magnitude")
        batches = tuple(map(int, r["stages"].split(",")))
        require(len(batches) == n and sum(batches) == len(edges[k]), "growth plan")
        i = 0
        for size in batches:
            group = by_target(edges[k][i:i+size])
            require(size >= 0 and all(len(l) <= 32//n for l in group.values()), "stage budget")
            i += size
        weights = tuple(float(v) for v in r["weights"].split(",") if v)
        masses = Counter()
        out = ports[seed][4:]
        strength = Counter()
        for (src, j, sign), v in zip(edges[k], weights, strict=True):
            require(0 <= v <= .25, "weight cap")
            masses[j] += v
            if j in out:
                strength[sign] += v/4
        require(max(masses.values(), default=0) <= 1.500001, "total budget")
        counts[k] = batches
        stats[k] = strength["E"], strength["I"], sum(w == 0 for w in weights)
        saved[k] = weights
    for s, d in product(seeds, range(4)):
        first = by_target(edges[s, d, "fixed"])
        for arm, (plan, _) in ARMS.items():
            k = s, d, arm
            require(edges[k] == edges[s, d, plan] and counts[k] == counts[s, d, plan],
                    "change of earlier sources during consolidation")
            if plan.startswith("deferred-"):
                require(by_target(edges[k]) == first, "changed delayed target list")
            if plan in PLANS and plan != "fixed":
                start = by_target(edges[k][:counts[k][0]])
                require(start == {j: l[:8] for j, l in first.items()}, "initial sources")
        require(counts[s, d, "local"] == counts[s, d, "random"], "random scheduling")
        for arm in ("block-e", "block-i"):
            k = s, d, arm
            require(saved[k] == saved[s, d, "local"] and counts[k] == counts[s, d, "local"],
                    "intervention affected training")
    return stats


def report(path):
    stats = validate(path, TEST)
    result, _ = score(path, TEST, ARMS, CYCLE[::-1], {a: t for a, (_, t) in ARMS.items()})
    by_light = lights(path)
    print("arm points full singles output-E/I zero complete/missing/other for 190,235")
    for a in ARMS:
        moments = [round(mean(v), 4) for v in zip(*(stats[s, d, a] for s, d in product(TEST, range(4))))]
        split = [x[a, b] for x in by_light for b in (190, 235)]
        require(sum(split[:2]) == result[a][0][1], "complete count")
        print(a, *result[a][0], *moments, *split)
    resources(path, TEST)
    compare(result, "local", "fixed")
    for a, b in (("full", "full-16"), ("local-16", "full-16")):
        gain = result[a][0][0] - result[b][0][0]
        wins = sum(result[a][1][s][0] > result[b][1][s][0] for s in TEST)
        print(a, b, gain, wins, gain >= 48 and wins >= 14)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_consolidation")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "consolidation", str(seed)], args.jobs)
    report(args.run or args.report)


if __name__ == "__main__":
    main()
