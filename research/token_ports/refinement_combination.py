"""Cross complementary selection with practice masks and illumination."""
import argparse
from itertools import product
from pathlib import Path
import subprocess

from audit import require
from local import CONTROLS, HERE, MODEL, collect, layout
from refinement_maturation import by_target
from refinement_variety import summarize

TEST = range(15561, 15581)
PLANS = tuple(prefix + plan for prefix in ("", "plain-")
              for plan in ("fixed", "old-varied", "mid", "local"))
ARMS = {**{a + "-16": 16 for a in PLANS}, **dict.fromkeys((*PLANS, *CONTROLS), 32)}


def reference(name):
    return "plain-fixed" if name.startswith("plain-") else "fixed"


def report(path):
    results = summarize(path, TEST, ARMS, reference)
    ports, edges = layout(path, TEST, ARMS)
    for s, d in product(TEST, range(4)):
        plain = by_target(edges[s, d, "plain-fixed"])
        complementary = by_target(edges[s, d, "fixed"])
        for j in ports[s]:
            require(plain[j] and complementary[j] and plain[j][0] == complementary[j][0],
                    "first candidate changed")
    for suffix in ("-16", ""):
        def effect(prefix, s):
            end = results[prefix + "local" + suffix][1][s]
            start = results[prefix + "fixed" + suffix][1][s]
            return tuple(b - a for a, b in zip(start, end))

        gains = [effect("", s) for s in TEST]
        diff, full, single = map(sum, zip(*gains))
        wins = sum(d[0] > 0 for d in gains)
        cross = [effect("", s)[0] - effect("plain-", s)[0] for s in TEST]
        cross_wins = sum(x > 0 for x in cross)
        print("cycles", ARMS["local" + suffix], "practice points/full/single/wins",
              diff, full, single, wins, "interaction", sum(cross), cross_wins)
        if not suffix:
            print("practice", diff >= 48 and wins >= 14 and single >= 0,
                  "interaction", sum(cross) >= 48 and cross_wins >= 14)
    complete = results["local"][0][1]
    margins = [complete - results[a][0][1] for a in ("base", "random", "independent")]
    print("quality", complete >= 816 and min(margins) >= 240, "margins", *margins)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_combination")
    parser.add_argument("--jobs", type=int, default=5)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", "combination", str(seed)], args.jobs)
    report(args.run or args.report)


if __name__ == "__main__":
    main()
