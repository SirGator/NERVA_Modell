"""Verify the use of a local spike event during paired practice."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import subprocess

from audit import require, rows
from local import CONTROLS, HERE, MODEL, CYCLE, layout, score, resources, compare, collect

DEV = range(15371, 15381)
TEST = range(15381, 15401)
SOURCES = ("own", "paired", "burst")
GRID = tuple(f"{name}-{stat}-{rate}" for rate, name, stat in
             product((3, 10, 30), SOURCES, ("raw", "centered")))


def trial(root, dev, choice, jobs):
    series = "development" if dev else "confirmation"
    extra = [] if dev else [choice]
    collect(root / series, DEV if dev else TEST, lambda seed: [
        "--four", "--local", "refinement", "event", series, str(seed), *extra], jobs)


def report(root, choice=None):
    dev = choice is None
    path = root / ("development" if dev else "confirmation")
    seeds = DEV if dev else TEST
    if dev:
        arms = ("fixed", *GRID)
    else:
        source, _, _ = choice.split("-")
        arms = ("fixed", *(s for s in SOURCES if s != source), *CONTROLS)
    _, edges = layout(path, seeds, arms)
    data = {}
    totals = {a: [0]*6 for a in arms}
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
        events = tuple(map(int, r["events"].split(",")))
        require(len(events) == 6 and all(0 <= x <= (256, 768)[i%2] for i, x in enumerate(events))
                and events[4] <= events[2] and events[5] <= events[3], "event counts")
        for i, v in enumerate(events):
            totals[arm][i] += v
        data[k] = r["weights"], events
    if not dev:
        for seed, swap, arm in product(seeds, range(4), ("block-e", "block-i")):
            require(data[seed, swap, arm] == data[seed, swap, "local"], "block changed training")
    result, _ = score(path, seeds, arms, CYCLE[::-1], dict.fromkeys(arms, 16))
    missing, other = Counter(), Counter()
    for r in rows(path / "results.tsv"):
        target = (int(r["class"]) + int(r["swap"])) % 4
        missing[r["arm"]] += int(r["spikes"+str(target)]) == 0
        other[r["arm"]] += sum(int(r["spikes"+str(i)]) > 0 for i in range(4) if i != target)
    print("arm points full singles missing extra-active events (self, paired, burst, each match/other)")
    for arm in arms:
        print(arm, *result[arm][0], missing[arm], other[arm], *totals[arm])
    resources(path, seeds)
    if dev:
        best = max(GRID, key=lambda a: result[a][0])
        print("selected", best, flush=True)
        return best
    compare(result, "local", "fixed")
    if source != "own":
        local, own = (result[a] for a in ("local", "own"))
        gain = local[0][0] - own[0][0]
        wins = sum(local[1][seed][0] > own[1][seed][0] for seed in seeds)
        print("specific paired signal", gain, wins, gain >= 48 and wins >= 14)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_event")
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
