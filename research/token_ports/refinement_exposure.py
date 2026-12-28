"""Cross the encoder's existing gain adaptation with visual synaptic release."""
import argparse
from itertools import product
from pathlib import Path
import subprocess

from audit import require, rows
from local import HERE, MODEL, collect, layout
from refinement_order_light import audit_weights, score, compare
from refinement_light import LIGHT

TEST = range(22371, 22411)
ARMS = ["static", "release", "exposure", "combined", "random", "test-only"]


def report(path):
    ports, edges = layout(path, TEST, ARMS)
    audit_weights(path, "exposure", ports, edges)
    weights = {(int(r["seed"]), int(r["swap"]), r["arm"]): r["weights"] for r in rows(path / "edges.tsv")}
    for s, d in product(TEST, range(4)):
        k, l = (s, d, "static"), (s, d, "test-only")
        require(edges[k] == edges[l] and weights[k] == weights[l], "switch changed learned parameters")
        ref, random = edges[s, d, "exposure"], edges[s, d, "random"]
        require([(j,p) for i,j,p in ref] == [(j,p) for i,j,p in random], "unmatched random")
    _, full = score(path, TEST, ARMS, "exposure")
    compare(full, TEST, ["static", "test-only", "random"], "exposure")
    for a in ("release", "exposure"):
        def delta(b, s):
            return full["combined", b, s] - full[a, b, s]
        diffs = [sum(delta(b, s) for b in LIGHT) for s in TEST]
        mid = sum(delta(b, s) for b, s in product((190, 235), TEST))
        wins = sum(d > 0 for d in diffs)
        passed = sum(diffs) >= 384 and wins >= 26 and mid >= -76
        print("combined minus", a, sum(diffs), "middle", mid, "wins", wins, "passes", passed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_exposure")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", "exposure", str(seed)], args.jobs, compact=True)
    report(args.run or args.report)
