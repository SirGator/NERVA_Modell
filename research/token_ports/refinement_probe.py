"""Look for local response differences before the new contacts have been installed."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from math import isfinite
from pathlib import Path
from statistics import mean
import subprocess

from audit import require, rows
from local import CYCLE, HERE, MODEL, collect, layout, resources
from refinement_repeat import ARMS, TEST


def report(path):
    ref = HERE / "refinement_repeat"
    p, e = layout(path, TEST, ["probe"])
    q, m = layout(ref, TEST, ARMS)
    require(p == q and all(m[s,d,"local"] == v for (s,d,a),v in e.items()),
            "replay differs from the original recruitment")
    quiet = Counter()
    for r in rows(ref / "results.tsv"):
        if r["arm"] == "local":
            port = (int(r["class"]) + int(r["swap"])) % 4
            quiet[int(r["seed"]), port] += int(r["spikes"+str(port)]) == 0
    samples = defaultdict(list)
    counts, visited = Counter(), set()
    for r in rows(path / "results.tsv"):
        s, d, pair, i = key = tuple(int(r[k]) for k in ("seed", "swap", "pair", "index"))
        require(key not in visited, "duplicate signal")
        visited.add(key)
        match = (CYCLE[::-1][i % 16] + d) % 4 == pair
        values = tuple(float(r[k]) for k in ("image_input", "later_input",
                                            "image_output", "later_output"))
        require(all(isfinite(v) and v >= 0 for v in values), "invalid observation")
        samples[s, pair, match].append(values)
        counts[match, values[1] > 2.] += 1
    require(visited == set(product(TEST, range(4), range(4), range(64))), "incomplete probe")
    print("input > 2, input <= 2", [(counts[b, True], counts[b, False]) for b in (True, False)])

    def describe(pairs):
        return [round(mean(v), 4) for flag in (True, False) for v in zip(
            *(x for k in pairs for x in samples[*k, flag]), strict=True)]

    for group in (True, False):
        group_keys = [k for k in quiet if (quiet[k] >= 12) == group]
        print("at least 12 omissions", group, len(group_keys), sum(quiet[k] for k in group_keys),
              *describe(group_keys))
        if group:
            for k in sorted(group_keys, key=quiet.get, reverse=True):
                print(k, quiet[k], *describe([k]))
    resources(path, TEST)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_probe")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", "probe", str(seed)], args.jobs)
    report(args.run or args.report)
