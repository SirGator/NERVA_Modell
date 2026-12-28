"""Cross the timing of two existing input mechanisms and lesion the learned circuit."""
import argparse
from itertools import product
from pathlib import Path
import subprocess

from audit import require, rows
from local import HERE, MODEL, collect, layout
from refinement_order_light import audit_weights, score, compare

TEST = range(22411, 22451)
SWITCHES = [("static", "late-both"), ("release", "late-exposure"),
            ("exposure", "late-release"), ("combined", "stop-release")]
ARMS = [arm for pair in SWITCHES for arm in pair] + ["random"]


def report(path):
    ports, edges = layout(path, TEST, ARMS)
    audit_weights(path, "combined", ports, edges)
    weights = {(int(r["seed"]), int(r["swap"]), r["arm"]): r["weights"] for r in rows(path / "edges.tsv")}
    for s, d in product(TEST, range(4)):
        for a, b in SWITCHES:
            k, l = (s, d, a), (s, d, b)
            require(edges[k] == edges[l] and weights[k] == weights[l], "switch changed learned parameters")
        ref, random = edges[s, d, "combined"], edges[s, d, "random"]
        require([(j,p) for i,j,p in ref] == [(j,p) for i,j,p in random], "unmatched random")
        require(ref != random, "random control unchanged")
    _, full = score(path, TEST, ARMS, "combined")
    compare(full, TEST, ARMS, "combined")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_assembly")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", "assembly", str(seed)], args.jobs, compact=True)
    report(args.run or args.report)
