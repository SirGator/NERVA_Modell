"""Check receiver-level gains, total-matched control and sensory decisions."""
import argparse
from collections import Counter
from itertools import product
from math import fsum, isclose
from pathlib import Path
import subprocess
from statistics import median

from audit import require, rows
from four import winner, read_trace
from local import CONTROLS, HERE, MODEL, CYCLE, layout, score, resources, compare, collect

DEV = range(15341, 15351)
TEST = range(15351, 15371)
GRID = tuple(f"{name}-{level}" for name, levels in (
    ("sum", (80, 100, 120, 140, 150)),
    ("exc", (70, 85, 100, 115, 130)),
    ("net", (65, 80, 95, 110, 125))) for level in levels)


def trial(root, dev, choice, jobs):
    series = "development" if dev else "confirmation"
    extra = [] if dev else [choice]
    collect(root / series, DEV if dev else TEST, lambda seed: [
        "--four", "--local", "refinement", "scale", series, str(seed), *extra], jobs)


def parse(s):
    return tuple(map(float, s.split(","))) if s else ()


def check_weights(ports, edges, old, new, setting, common):
    require(len(old) == len(new) == len(edges), "missing strengths")
    require(all(0 <= v <= .25 for weights in (old, new) for v in weights), "contact cap")
    total = predicted = 0.
    multipliers = []
    basis, target = setting.split("-")
    for j in ports:
        ids = [idx for idx, (_, post, _) in enumerate(edges) if post == j]
        before = fsum(old[i] for i in ids)
        after = fsum(new[i] for i in ids)
        require(max(before, after) <= 1.500001, "total cap")
        if j in ports[:4] or before == 0:
            require(all(old[i] == new[i] for i in ids), "input or silent receiver changed")
            continue
        maximum = max(old[i] for i in ids)
        exc = fsum(old[i] for i in ids if edges[i][2] == "E")
        value = {"sum": before, "exc": exc, "net": 2*exc-before}[basis]
        cap = min(.25 / maximum, 1.5 / before)
        gain = min(cap, (int(target)/100)/value) if value > 0 else 1.
        predicted += gain * before
        total += after
        if common:
            gain = after / before
            multipliers.append((gain, cap))
        for i in ids:
            require(isclose(new[i], old[i]*gain, rel_tol=2e-6, abs_tol=1e-8), "wrong local scaling")
    require(abs(total-predicted) < 2e-6, "unmatched total")
    for g, cap in multipliers:
        require(abs(g-min(cap, max(v for v, _ in multipliers))) < 2e-6, "unequal common factor")


def report(root, choice=None):
    dev = choice is None
    path = root / ("development" if dev else "confirmation")
    seeds = DEV if dev else TEST
    arms = ("fixed", *GRID) if dev else ("fixed", "common", *CONTROLS)
    ports, edges = layout(path, seeds, arms)
    data = {}
    for r in rows(path / "edges.tsv"):
        seed, swap, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        require(r["cycles"] == "16" and r["cancelled"] == "0", "timing or cancelled arrival")
        old, w = parse(r["before"]), parse(r["weights"])
        if arm == "fixed":
            require(old == w, "reference changed")
        else:
            check_weights(ports[seed], edges[k], old, w, choice or arm, arm == "common")
        data[k] = old, w
    for s, d, arm in product(seeds, range(4), arms):
        key = s, d, arm
        if arm not in ("base", "independent", "random"):
            ref = s, d, "fixed"
            require(edges[ref] == edges[key] and data[ref][0] == data[key][0], "training changed")
        if arm.startswith("block-"):
            require(data[key] == data[s, d, "local"], "block changed magnitude")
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
    local, uniform = (result[a] for a in ("local", "common"))
    gain = local[0][0] - uniform[0][0]
    wins = sum(local[1][seed][0] > uniform[1][seed][0] for seed in seeds)
    print("specific scaling", gain, wins, gain >= 48 and wins >= 14)


def baseline():
    """Disjoint confirmation graphs. Each uses the identical unscaled rule."""
    totals = []
    singles = 0
    roots = (("refinement", "local", 15291), ("refinement_current", "fixed", 15321),
             ("refinement_scale", "fixed", 15351))
    for study, arm, first in roots:
        data = {}
        for r in rows(HERE / study / "confirmation/results.tsv"):
            if r["arm"] != arm:
                continue
            key = int(r["seed"]), int(r["swap"]), int(r["index"])
            require(key not in data and int(r["class"]) == CYCLE[::-1][key[2] % 16], "test order")
            t = (int(r["class"]) + key[1]) % 4
            data[key] = winner(read_trace(r, "out")) == t and int(r["spikes"+str(t)]) > 0
        seeds = range(first, first+20)
        require(set(data) == set(product(seeds, range(4), range(48))), "missing test")
        full = [sum(all(data[s, d, i] for d in range(4)) for i in range(48)) for s in seeds]
        print(study, sum(data.values()), sum(full), min(full), median(full), max(full))
        totals.extend(full)
        singles += sum(data.values())
    print("pooled singles pairs min median max >=34", singles, sum(totals), min(totals),
          median(totals), max(totals), sum(n >= 34 for n in totals))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_scale")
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
    if root == HERE / "refinement_scale":
        baseline()


if __name__ == "__main__":
    main()
