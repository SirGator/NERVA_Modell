"""Recompute the use of tonic evidence after sensory contact formation."""
import argparse
from pathlib import Path
import subprocess

from audit import require
from local import CONTROLS, HERE, MODEL, collect, resources, score
from refinement_maturation import lights
from refinement_repeat import order
from refinement_variety import validate

DEV = range(22131, 22141)
TEST = range(22141, 22181)
DIVISORS = (0, 32, 8, 2, 1)
ARMS = ("fixed", "only-e", "only-i", *CONTROLS)


def calculate(path, seeds, arms):
    plans = dict.fromkeys(arms, 16)
    validate(path, seeds, plans, lambda a: arms[0])
    data, _ = score(path, seeds, plans, order, plans)
    by_light = lights(path)
    print("arm points full single full/quiet/competing at 190,235")
    for a in arms:
        split = [x[a, b] for x in by_light for b in (190, 235)]
        require(sum(split[:2]) == data[a][0][1], "complete count")
        print(a, *data[a][0], *split)
    resources(path, seeds)
    return data, by_light


def run(root, jobs):
    prefix = ("--four", "--local", "refinement", "variety", "update")
    initial = root / "development"
    if jobs:
        collect(initial, DEV, lambda s: [*prefix, str(s)], jobs)
    dev, _ = calculate(initial, DEV, [f"d{d}" for d in DIVISORS])
    chosen = max(DIVISORS[1:], key=lambda d: (*dev[f"d{d}"][0], d))
    print("choice", chosen, flush=True)
    test = root / "confirmation"
    if jobs:
        collect(test, TEST, lambda s: [*prefix, str(s), str(chosen)], jobs)
    data, (_, quiet, competing) = calculate(test, TEST, ARMS)
    points, full, single = data["local"][0]
    for ref, delta in (("fixed", 48), ("block-i", 96)):
        gain = points - data[ref][0][0]
        wins = sum(data["local"][1][s][0] > data[ref][1][s][0] for s in TEST)
        print(ref, gain, wins, gain >= delta and wins >= 26 and (
            ref != "fixed" or single >= data[ref][0][2]))
    margins = [full - data[a][0][1] for a in ("base", "random", "independent")]
    print("quality", full >= 1632 and min(margins) >= 480, "margins", *margins)
    missing, other = (sum(x["local", b] - x["fixed", b] for b in (190, 235))
                      for x in (quiet, competing))
    print("change", missing, other, missing <= -48 and other <= 48)
    factors = {
        "excitation": (1, 1, -1, -1),
        "inhibition": (1, -1, 1, -1),
        "interaction": (1, -1, -1, 1),
    }
    for label, coeff in factors.items():
        def effect(s, k):
            return sum(c * data[a][1][s][k] for c, a in
                       zip(coeff, ("local", "only-e", "only-i", "fixed"), strict=True))
        print(label, *(sum(effect(s, k) for s in TEST) / (1 if label == "interaction" else 2)
                       for k in range(3)), "positive", sum(effect(s, 0) > 0 for s in TEST))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_update")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
    run(args.run or args.report, args.jobs if args.run else None)
