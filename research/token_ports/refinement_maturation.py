"""Audit staged formation from the running spiking graph."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from statistics import mean
import subprocess

from audit import require, rows
from local import (CONTROLS, HERE, MODEL, CYCLE, layout, score, resources, compare,
                   collect, winner, read_trace)

TEST = range(15401, 15421)
ARMS = ("fixed", "deferred", "two", "eight", *CONTROLS)
STAGES = {"fixed": 1, "two": 2, "eight": 8, "base": 1}


def by_target(links):
    groups = defaultdict(list)
    for i, j, sign in links:
        groups[j].append((i, sign))
    return groups


def verify(path, seeds):
    ports, edges = layout(path, seeds, ARMS)
    detail, counts = {}, {}
    for r in rows(path / "edges.tsv"):
        seed, swap, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        require(r["cycles"] == "16" and r["cancelled"] == "0", "trajectory mismatch")
        stages = tuple(map(int, r["stages"].split(",")))
        n = len(stages)
        require(n == STAGES.get(arm, 4) and sum(stages) == len(edges[k]), "growth timing")
        cursor, mass = 0, Counter()
        for amount in stages:
            require(0 <= amount <= 8 * 32 // n, "invalid batch")
            group = by_target(edges[k][cursor:cursor+amount])
            require(all(len(l) <= 32 // n for l in group.values()), "per-stage cap")
            cursor += amount
        weights = tuple(float(v) for v in r["weights"].split(",") if v)
        for (_, j, _), w in zip(edges[k], weights, strict=True):
            require(0 <= w <= .25, "weight cap")
            mass[j] += w
        require(max(mass.values(), default=0) <= 1.500001, "budget exceeded")
        detail[k] = stages, weights
        inhibitory = [w for (_, j, sign), w in zip(edges[k], weights)
                      if j in ports[seed][4:] and sign == "I"]
        counts[k] = len(weights), sum(w > 0 for w in weights), len(inhibitory)/4, sum(inhibitory)/4

    overlap = []
    for s, d in product(seeds, range(4)):
        key = s, d, "local"
        for arm in ("block-e", "block-i"):
            require(detail[key] == detail[s, d, arm], "intervention affected training")
        require(detail[s, d, "random"][0] == detail[key][0], "random timing")
        fixed = by_target(edges[s, d, "fixed"])
        require(fixed == by_target(edges[s, d, "deferred"]), "deferred list changed")
        for arm in ("two", "local", "eight", "deferred"):
            k = s, d, arm
            slots = 32 // STAGES.get(arm, 4)
            first = by_target(edges[k][:detail[k][0][0]])
            require(first == {j: l[:slots] for j, l in fixed.items()}, "different start")
        overlap.append(len(set(edges[key]) & set(edges[s, d, "fixed"])))
    print("mean shared contacts local vs fixed", mean(overlap))
    return counts


def lights(path):
    hits, missing, other, full = Counter(), Counter(), Counter(), Counter()
    for r in rows(path / "results.tsv"):
        key = r["arm"], int(r["light"])
        target = (int(r["class"]) + int(r["swap"])) % 4
        fired = [int(r["spikes"+str(i)]) > 0 for i in range(4)]
        ok = fired[target] and winner(read_trace(r, "out")) == target
        hits[key, r["seed"], r["index"]] += ok
        missing[key] += not fired[target]
        other[key] += sum(fired) - fired[target]
    for (key, _, _), h in hits.items():
        full[key] += h == 4
    return full, missing, other


def report(path):
    counts = verify(path, TEST)
    result, _ = score(path, TEST, ARMS, CYCLE[::-1], dict.fromkeys(ARMS, 16))
    by_light = lights(path)
    print("arm points full singles links active per-output-I/mass complete/missing/other for 190,235")
    for arm in ARMS:
        all_edges = [counts[s, d, arm] for s, d in product(TEST, range(4))]
        split = [x[arm, b] for x in by_light for b in (190, 235)]
        require(sum(split[:2]) == result[arm][0][1], "complete count")
        print(arm, *result[arm][0], *map(mean, zip(*all_edges)), *split)
    resources(path, TEST)
    compare(result, "local", "fixed")
    local, deferred = (result[a] for a in ("local", "deferred"))
    gain = local[0][0] - deferred[0][0]
    wins = sum(local[1][seed][0] > deferred[1][seed][0] for seed in TEST)
    print("new selection", gain, wins, gain >= 48 and wins >= 14)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_maturation")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "maturation", str(seed)], args.jobs)
    report(args.run or args.report)


if __name__ == "__main__":
    main()
