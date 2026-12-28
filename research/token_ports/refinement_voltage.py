"""Audit subthreshold potential controls and independently score every picture."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import subprocess

from audit import require, rows
from local import CONTROLS, HERE, MODEL, CYCLE, score, resources, compare, collect
from refinement_maturation import lights
from refinement_variety import validate

DEV = range(15481, 15491)
TEST = range(15491, 15511)
GRID = [f"{k}-{low}-{high}-{stat}-{rate}" for k, (low, high), stat, rate in
        product((0, 25, 100), ((25, 25), (50, 50), (75, 25)), ("raw", "centered"), (10, 30))
        if k or low == 25]
ARMS = "fixed", "zero", "average", "shifted", *CONTROLS


def trial(root, dev, choice, jobs):
    series = "development" if dev else "confirmation"
    extra = [] if dev else [choice]
    collect(root / series, DEV if dev else TEST, lambda seed: [
        "--four", "--local", "refinement", "voltage", series, str(seed), *extra], jobs)


def diagnostic(path, arms, cycle):
    stats = {name: Counter() for name in arms}
    seen = {}
    for r in rows(path / "edges.tsv"):
        arm, shift = r["arm"], int(r["swap"])
        raw = r["voltage"]
        if arm in ("block-e", "block-i", "local"):
            require(seen.setdefault((r["seed"], shift), raw) == raw, "control changed training")
        counts = stats[arm]
        prefix = raw.split(",")
        require(len(prefix) == 1024, "incomplete voltage window")
        for idx, record in enumerate(prefix):
            f, z, v = map(float, record.split(":"))
            require(f in (0., 1.) and z in (0., 1.) and 0 <= v <= 1, "bad local response")
            k, t = divmod(idx, 64)
            j, i = divmod(t, 16)
            correct = j == (cycle[i] + shift + (k if arm == "independent" else 0)) % 4
            counts["missed"] += (not z and correct)
            counts["excess"] += (z and not correct)
            counts[int(z), int(f)] += 1
            counts[int(z), int(f), "sum"] += v
    return stats


def report(root, dev):
    seeds, arms, order = (DEV, ("fixed", *GRID), CYCLE) if dev else (TEST, ARMS, CYCLE[::-1])
    path = root / ("development" if dev else "confirmation")
    steps = dict.fromkeys(arms, 16)
    validate(path, seeds, steps)
    details = diagnostic(path, arms, order)
    results, _ = score(path, seeds, arms, order, steps)
    _, missing, other = lights(path)
    print("arm points full singles target-silent extra-active training burst misses/false-alarms")
    for a in arms:
        totals = [x[a, 190] + x[a, 235] for x in (missing, other)]
        print(a, *results[a][0], *totals, details[a]["missed"], details[a]["excess"])
    resources(path, seeds)
    if dev:
        options = sorted(a for a in GRID if not a.startswith("0-"))
        require(len(options) == 24, "wrong development grid")
        choice = max(options, key=lambda a: results[a][0])
        print("selected", choice, flush=True)
        return choice
    compare(results, "local", "fixed")
    best, per_graph = results["local"]
    for a in ("zero", "shifted", "average"):
        ref, baseline = results[a]
        gain = best[0]-ref[0]
        wins = sum(per_graph[s][0] > baseline[s][0] for s in seeds)
        print(a, gain, wins, gain >= 48 and wins >= 14 and best[2] >= ref[2])
    for arm in ("local", "zero", "fixed"):
        c = details[arm]
        for z, f in product(range(2), range(2)):
            print("voltage", arm, z, f, c[z, f], round(c[z, f, "sum"]/max(1, c[z, f]), 6))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_voltage")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    root = args.run or args.report
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        trial(root, True, None, args.jobs)
    best = report(root, True)
    if args.run:
        trial(root, False, best, args.jobs)
    report(root, False)


if __name__ == "__main__":
    main()
