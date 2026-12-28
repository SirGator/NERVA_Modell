"""Recompute the lighting intervention at fixed target, mask and prior trajectory."""
import argparse
from collections import Counter
from itertools import product
from math import exp
from pathlib import Path
import subprocess

from audit import require, rows
from four import winner, read_trace
from local import HERE, MODEL, collect, layout, resources
from refinement_repeat import order

TEST = range(22181, 22221)
LIGHT = (160, 190, 235, 255)
MAIN = ("on", "input", "output", "both")
CASES = [(b, a) for b in LIGHT for a in (MAIN if b in (190, 235) else ("on", "both"))]


def contacts(path):
    ports, edges = layout(path, TEST, ["trained"])
    count = 0
    for r in rows(path / "edges.tsv"):
        k = int(r["seed"]), int(r["swap"]), "trained"
        sums = Counter()
        for (src, dst, sign), w in zip(edges[k], map(float, r["weights"].split(",")), strict=True):
            require(0 <= w <= .25, "weight cap")
            sums[dst] += w
        require(set(sums) == set(ports[k[0]]) and max(sums.values()) <= 1.500001, "budget")
        for z in r["cancelled"].split(","):
            if z:
                i, b, a, n = z.split(":")
                require(int(i) in range(48) and (int(b), a) in CASES
                        and a != "on" and int(n) > 0, "arrival control")
                count += int(n)
    print("cancelled arrivals", count)


def responses(path):
    take = rows(path / "results.tsv")
    hits, quiet, other = (Counter() for _ in range(3))
    changes = Counter()
    for s, d in product(TEST, range(4)):
        cycle = order(s, "local") * 3
        reference = []
        for i, c in enumerate(cycle):
            count = cycle[:i].count(c)
            t = 1 + 320*98000 + 50000 + i*100000
            initial = None
            previous = {}
            for b, a in CASES:
                row = next(take)
                conditions = ("seed", "swap", "index", "class", "omit", "light", "start_us", "end_us")
                expected = s, d, i, c, 2+count//2, b, t, t+49999
                require(a == row["arm"] and tuple(int(row[x]) for x in conditions) == expected,
                        "unexpected stimulus")
                start, inputs, out = (read_trace(row, k) for k in ("before", "in", "out"))
                if initial is None:
                    initial = start
                require(initial == start, "unmatched history")
                spikes = [int(row["spikes"+str(j)]) for j in range(4)]
                for pre, post, n in zip(start, out, spikes, strict=True):
                    require(n >= 0 and n*exp(-1) - 1e-5 <= post-pre*exp(-1) <= n+1e-5, "invalid decay")
                y = (c+d) % 4
                active = spikes[y] > 0
                hits[b, a, s, i] += active and winner(out) == y
                quiet[b, a] += not active
                other[b, a] += sum(n > 0 for n in spikes) - int(active)
                if a == "on":
                    previous[b] = active
                    if b == (190, 235)[count % 2]:
                        reference.append(dict(row, arm="reference"))
                if a == "both":
                    changes[b, previous[b], active] += 1
        require(len(reference) == 48 and all(next(take) == r for r in reference),
                "ordinary trajectory changed")
    require(next(take, None) is None, "extra decisions")
    return hits, quiet, other, changes


def report(path):
    contacts(path)
    hits, quiet, other, changes = responses(path)
    full = Counter()
    print("light arm full single quiet competing")
    for b, a in CASES:
        single = 0
        for s, i in product(TEST, range(48)):
            full[b, a, s] += hits[b, a, s, i] == 4
            single += hits[b, a, s, i]
        print(b, a, sum(full[b, a, s] for s in TEST), single, quiet[b, a], other[b, a])
    for b in LIGHT:
        print("target absent to active and reverse", b, changes[b, False, True], changes[b, True, False])
        require(quiet[b,"on"] - quiet[b,"both"] ==
                changes[b, False, True] - changes[b, True, False], "wrong marginal")
    for name in ("input", "output", "both"):
        def effect(b, s):
            return full[b, "on", s] - full[b, name, s]
        delta = [effect(235, s) - effect(190, s) for s in TEST]
        wins = sum(d > 0 for d in delta)
        print(name, sum(delta), wins, "primary" if name == "both" else "secondary",
              sum(delta) >= 96 and wins >= 26)
    silence = quiet[190,"on"] - quiet[190,"both"] - quiet[235,"on"] + quiet[235,"both"]
    print("missing", silence, silence >= 96)
    resources(path, TEST)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_light")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, TEST, lambda seed: [
            "--four", "--local", "refinement", "variety", "light", str(seed)], args.jobs)
    report(args.run or args.report)
