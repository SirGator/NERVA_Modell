"""Audit the cross-over of sensory state and new contact identities."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import subprocess

from local import CONTROLS, HERE, MODEL, collect, layout
from refinement_variety import summarize

TEST = range(15581, 15601)
ARMS = dict.fromkeys(("fixed", "fv", "vf", *CONTROLS), 16)


def reference(arm):
    return "fixed" if arm in ("fixed", "vf") else "local"


def report(path):
    results = summarize(path, TEST, ARMS, reference)
    _, edges = layout(path, TEST, ARMS)
    signs = Counter()
    for s, d in product(TEST, range(4)):
        old = set(edges[s, d, "fixed"])
        new = set(edges[s, d, "local"])
        for arm, contacts in [("F", old), ("V", new), ("common", old & new)]:
            signs.update((arm, p) for i, j, p in contacts)
    print("counts", dict(signs))
    totals = []
    for s in TEST:
        ff, fv, vf, vv = (results[a][1][s][0] for a in ("fixed", "fv", "vf", "local"))
        sources = (fv - ff + vv - vf) / 2
        state = (vf - ff + vv - fv) / 2
        totals.append((vv - ff, sources, state, vv - vf - fv + ff))
    gains = [sum(col) for col in zip(*totals)]
    wins = [sum(k > 0 for k in col) for col in zip(*totals)]
    print("total sources state interaction", gains, "wins", wins)
    _, full, single = results["local"][0]
    margins = [full - results[a][0][1] for a in ("base", "random", "independent")]
    print("primary", gains[0] >= 48 and wins[0] >= 14 and single >= results["fixed"][0][2],
          "sources", gains[1] >= 24 and wins[1] >= 14,
          "quality", full >= 816 and min(margins) >= 240, "margins", *margins)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_imprint")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", "imprint", str(seed)], args.jobs)
    report(args.run or args.report)


if __name__ == "__main__":
    main()
