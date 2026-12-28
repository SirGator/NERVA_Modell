"""Audit the new sensory order including branches from the same trained graph."""
import argparse
from collections import Counter
from itertools import product
from statistics import median, stdev
from pathlib import Path
import subprocess

from audit import require, rows
from local import CONTROLS, HERE, MODEL, CYCLE, collect, resources, score
from refinement_maturation import lights
from refinement_variety import validate

TEST = range(22051, 22091)
ARMS = ("original-fixed", "original-local", "fixed", *CONTROLS)


def order(seed, arm):
    if arm.startswith("original-"):
        return CYCLE[::-1]
    result = list(CYCLE)
    mask = (1 << 64) - 1
    state = seed ^ 0x84b9dd00b1c75eef
    for i in range(15, 0, -1):
        state = (state + 0x9e3779b97f4a7c15) & mask
        x = ((state ^ (state >> 30)) * 0xbf58476d1ce4e5b9) & mask
        x = ((x ^ (x >> 27)) * 0x94d049bb133111eb) & mask
        j = (x ^ (x >> 31)) % (i + 1)
        result[i], result[j] = result[j], result[i]
    return tuple(result)


def misses(path, scores):
    """Exploratory breakdown after the planned absolute threshold failed."""
    quiet = Counter()
    for r in rows(path / "results.tsv"):
        if r["arm"] == "local":
            target = (int(r["class"]) + int(r["swap"])) % 4
            quiet[int(r["seed"]), target] += int(r["spikes" + str(target)]) == 0
    for a in ("local", "original-local", "fixed", "block-i"):
        values = {s: scores[a][1][s][1] for s in TEST}
        print(a, "median", median(values.values()), "stdev", round(stdev(values.values()), 2),
              "under 16", [s for s in TEST if values[s] < 16])
    for s in TEST:
        if scores["local"][1][s][1] < 16:
            print("low", s, *(scores[a][1][s][1] for a in ("original-local", "local", "block-i")),
                  "missing spikes", *(quiet[s, i] for i in range(4)))


def report(path):
    plans = dict.fromkeys(ARMS, 16)

    def reference(a):
        return "fixed" if a.endswith("fixed") else "local"

    validate(path, TEST, plans, reference)
    weights = {(int(r["seed"]), int(r["swap"]), r["arm"]): r["weights"]
               for r in rows(path / "edges.tsv")}
    for s, d, arm in product(TEST, range(4), ("fixed", "local")):
        require(weights[s, d, arm] == weights[s, d, "original-" + arm], "changed branch")
    probes = {order(s, "local") for s in TEST}
    require(len(probes) == len(TEST) and CYCLE[::-1] not in probes, "repeated sequence")
    scores, _ = score(path, TEST, plans, order, plans)
    by_light = lights(path)
    print("arm points full single full/quiet/competing at 190,235")
    for a in ARMS:
        split = [x[a, b] for x in by_light for b in (190, 235)]
        require(sum(split[:2]) == scores[a][0][1], "complete count")
        print(a, *scores[a][0], *split)
    resources(path, TEST)
    points, full, single = scores["local"][0]
    for ref, delta in (("fixed", 48), ("block-i", 96)):
        gain = points - scores[ref][0][0]
        wins = sum(scores["local"][1][s][0] > scores[ref][1][s][0] for s in TEST)
        print(ref, gain, wins, gain >= delta and wins >= 26 and (
            ref != "fixed" or single >= scores[ref][0][2]))
    margins = [full - scores[a][0][1] for a in ("base", "random", "independent")]
    print("quality", min(full, scores["original-local"][0][1]) >= 1632
          and min(margins) >= 480, "margins", *margins)
    misses(path, scores)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_repeat")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", "repeat", str(seed)], args.jobs)
    report(args.run or args.report)
