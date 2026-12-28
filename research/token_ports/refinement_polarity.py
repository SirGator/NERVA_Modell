"""Audit polarity-matched replay, crossover and individual source replacements."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import subprocess

from audit import require
from local import CONTROLS, HERE, MODEL, collect, layout
from refinement_variety import summarize

TEST = range(22001, 22021)
ARMS = dict.fromkeys(("fv", "vf", "vv", "only-i", "only-e", *CONTROLS), 16)


def reference(arm):
    return "local" if arm in ("block-e", "block-i") else arm


def verify(edges, seeds):
    counts, overlap = Counter(), Counter()
    for s, d in product(seeds, range(4)):
        def sources(arm):
            return edges[s, d, arm]

        def pattern(arm):
            return [(j, p) for i, j, p in sources(arm)]

        require(pattern("local") == pattern("fv") and pattern("vv") == pattern("vf"),
                "truncated replay or changed polarity")
        for group in ("I", "E"):
            matched = [b if a[2] == group else a for a, b in zip(
                sources("local"), sources("fv"), strict=True)]
            require(matched == sources("only-" + group.lower()), "incorrect source intervention")
        for arm in ("local", "fv", "vf", "vv"):
            counts.update((arm, p) for i, j, p in sources(arm))
            common = set(sources("local")) & set(sources(arm))
            overlap.update((arm, p) for i, j, p in common)
    print("counts", dict(counts), "shared with FF", dict(overlap))


def report(path):
    results = summarize(path, TEST, ARMS, reference)
    _, edges = layout(path, TEST, ARMS)
    verify(edges, TEST)
    totals = []
    for s in TEST:
        ff, fv, vf, vv, inh, ex = (results[a][1][s][0]
                                   for a in ("local", "fv", "vf", "vv", "only-i", "only-e"))
        signs = (ff - vf + fv - vv) / 2
        sources = (ff - fv + vf - vv) / 2
        totals.append((ff - vv, signs, sources, ff - inh, ff - ex, ff - fv - vf + vv))
    gains = [sum(col) for col in zip(*totals)]
    wins = [sum(k > 0 for k in col) for col in zip(*totals)]
    print("total signs sources I E interaction", gains, "wins", wins)
    _, full, _ = results["local"][0]
    margins = [full - results[a][0][1] for a in ("base", "random", "independent")]
    print("signs", gains[1] >= 48 and wins[1] >= 14, "sources", gains[2] >= 48 and wins[2] >= 14,
          "I", gains[3] >= 24 and wins[3] >= 14,
          "quality", full >= 816 and min(margins) >= 240, "margins", *margins)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_polarity")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", "polarity", str(seed)], args.jobs)
    report(args.run or args.report)


if __name__ == "__main__":
    main()
