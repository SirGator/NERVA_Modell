"""Audit the local paired signal at birth and during the subsequent practice."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import subprocess

from audit import require, rows
from local import CONTROLS, HERE, MODEL, collect, layout, resources, score
from refinement_maturation import lights
from refinement_repeat import order
from refinement_variety import validate

TEST = range(22091, 22131)
ARMS = ("fixed", "birth", "practice", "delay", *CONTROLS)


def report(path):
    plans = dict.fromkeys(ARMS, 16)

    def reference(arm):
        if arm in ("block-e", "block-i", "birth"):
            return "local"
        return "fixed" if arm == "practice" else arm

    validate(path, TEST, plans, reference)
    ports, graph = layout(path, TEST, plans)
    signs = Counter()
    for s, d in product(TEST, range(4)):
        for a in ("fixed", "birth", "practice", "local", "delay"):
            edges = graph[s, d, a]
            require(len(edges) == 256, "unfilled budget")
            inp, out = ports[s][:4], ports[s][4:]
            require([e for e in edges if e[1] in inp] ==
                    [e for e in graph[s, d, "fixed"] if e[1] in inp], "changed input contacts")
            signs[a] += sum(j in out and p == "I" for i, j, p in edges)
    quiet = Counter()
    for r in rows(path / "results.tsv"):
        j = (int(r["class"]) + int(r["swap"])) % 4
        quiet[r["arm"], int(r["seed"]), j] += int(r["spikes"+str(j)]) == 0
    weak = [(s, j) for s, j in product(TEST, range(4)) if quiet["local", s, j] >= 12]
    print("cells selected after test", weak,
          *(sum(quiet[a, s, j] for s, j in weak) for a in ("local", "block-i")))
    data, _ = score(path, TEST, plans, order, plans)
    by_light = lights(path)
    print("arm points full single I cells full/quiet/competing at 190,235")
    for a in ARMS:
        split = [x[a, b] for x in by_light for b in (190, 235)]
        require(sum(split[:2]) == data[a][0][1] and sum(split[2:4]) ==
                sum(quiet[a, s, j] for s, j in product(TEST, range(4))), "counts")
        cells = sum(quiet[a, s, j] >= 12 for s, j in product(TEST, range(4)))
        print(a, *data[a][0], signs.get(a, "-"), cells, *split)
    resources(path, TEST)
    points, full, single = data["local"][0]
    for ref, delta, k in (("fixed", 48, 0), ("delay", 480, 1), ("block-i", 96, 0)):
        gain = data["local"][0][k] - data[ref][0][k]
        wins = sum(data["local"][1][s][0] > data[ref][1][s][0] for s in TEST)
        print(ref, gain, wins, gain >= delta and wins >= 26 and (
            ref != "fixed" or single >= data[ref][0][2]))
    margins = [full - data[a][0][1] for a in ("base", "random", "independent")]
    print("quality", full >= 1632 and min(margins) >= 480, "margins", *margins)
    for name, scale, arms in (
        ("birth", 2, ("local", "birth", "practice", "fixed")),
        ("practice", 2, ("local", "practice", "birth", "fixed")),
        ("interaction", 1, ("local", "fixed", "birth", "practice"))
    ):
        def effect(s, k):
            a, b, c, d = (data[arm][1][s][k] for arm in arms)
            return (a+b-c-d)/scale
        print(name, *(sum(effect(s, k) for s in TEST) for k in range(3)),
              "positive", sum(effect(s, 0) > 0 for s in TEST))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_neighbor")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", "neighbor", str(seed)], args.jobs)
    report(args.run or args.report)
