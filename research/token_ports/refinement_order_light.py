"""Audit four brightness probes and the order of the same training frames."""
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
from refinement_light import LIGHT

DEV = range(22221, 22231)
TEST = range(22231, 22271)
GRID = [f"{b}-{name}" for b, name in product((160, 185, 210), ("mix", "low", "high"))]
REF = "210-mix"
BLOCKS = ["block-e", "block-i"]


def plans(chosen):
    if chosen is None:
        return GRID
    require(chosen in GRID and chosen != REF, "unknown lighting selection")
    return [p for p in GRID if p[:3] == chosen[:3] or p == REF] + ["random"]


def contacts(path, seeds, arms, chosen):
    ports, edges = layout(path, seeds, arms)
    for s, d, arm in product(seeds, range(4), arms):
        actual = edges[s, d, arm]
        origin = edges[s, d, REF]
        if arm == "random":
            require([(j, p) for i, j, p in origin] == [(j, p) for i, j, p in actual], "unmatched random")
        else:
            require(actual == origin, "recruitment changed between presentations")
    audit_weights(path, chosen, ports, edges)


def audit_weights(path, chosen, ports, edges, *, allow_silent_outputs=()):
    cancelled = 0
    for r in rows(path / "edges.tsv"):
        k = s, d, arm = int(r["seed"]), int(r["swap"]), r["arm"]
        sums = Counter()
        for (_, dst, _), w in zip(edges[k], map(float, r["weights"].split(",")), strict=True):
            require(0 <= w <= .25, "weight cap")
            sums[dst] += w
        # A silent receiver without evidence may form no afferent in a
        # named intervention. The original arms must cover all eight ports.
        required = ports[s][:4] if arm in allow_silent_outputs else ports[s]
        require(set(required) <= set(sums) <= set(ports[s]) and max(sums.values()) <= 1.500001, "budget")
        for item in r["cancelled"].split(","):
            if item:
                i, b, lesion, n = item.split(":")
                require(arm == chosen and int(i) in range(48) and int(b) in LIGHT
                        and lesion in BLOCKS and int(n) > 0, "arrival control")
                cancelled += int(n)
    print("cancelled arrivals", cancelled)


def answers(path, seeds, arms, chosen, *, offsets=None):
    take = rows(path / "results.tsv")
    hits, quiet, other = (Counter() for _ in range(3))
    for s, d in product(seeds, range(4)):
        cycle = order(s, "local") * 3
        for arm in arms:
            variants = [arm, *BLOCKS] if arm == chosen else [arm]
            reference = []
            for i, c in enumerate(cycle):
                count = cycle[:i].count(c)
                t = 1 + 320*98000 + 50000 + i*100000 + (0 if offsets is None else offsets[arm])
                initial = None
                for b, a in product(LIGHT, variants):
                    row = next(take)
                    fields = ("seed", "swap", "index", "class", "omit", "light", "start_us", "end_us")
                    expected = s, d, i, c, 2+count//2, b, t, t+49999
                    require(a == row["arm"] and tuple(int(row[x]) for x in fields) == expected,
                            "unexpected stimulus")
                    start, _, out = (read_trace(row, k) for k in ("before", "in", "out"))
                    if initial is None:
                        initial = start
                    require(initial == start, "unmatched history")
                    spikes = [int(row["spikes"+str(j)]) for j in range(4)]
                    for pre, post, n in zip(start, out, spikes, strict=True):
                        require(n >= 0 and n*exp(-1) - 1e-5 <= post-pre*exp(-1) <= n+1e-5, "invalid decay")
                    y = (c+d) % 4
                    active = spikes[y] > 0
                    hits[a, b, s, i] += active and winner(out) == y
                    quiet[a, b] += not active
                    other[a, b] += sum(n > 0 for n in spikes) - int(active)
                    if a == arm and b == (190, 235)[count % 2]:
                        reference.append(dict(row, arm="check-"+arm))
            require(len(reference) == 48 and all(next(take) == r for r in reference),
                    "ordinary trajectory changed")
    require(next(take, None) is None, "extra decisions")
    return hits, quiet, other


def score(path, seeds, arms, chosen, *, offsets=None):
    hits, quiet, other = answers(path, seeds, arms, chosen, offsets=offsets)
    totals, full = {}, Counter()
    print("training plan, full by light, total, single, quiet and competing by light")
    for a in arms + (BLOCKS if chosen else []):
        single = 0
        for b, s, i in product(LIGHT, seeds, range(48)):
            full[a, b, s] += hits[a, b, s, i] == 4
            single += hits[a, b, s, i]
        by_light = [sum(full[a, b, s] for s in seeds) for b in LIGHT]
        totals[a] = (sum(by_light), single)
        print(a, by_light, *totals[a], [quiet[a, b] for b in LIGHT], [other[a, b] for b in LIGHT])
    resources(path, seeds)
    return totals, full


def compare(full, seeds, arms, chosen):
    for a in [*arms, *BLOCKS]:
        if a == chosen:
            continue
        def delta(b, s):
            return full[chosen, b, s] - full[a, b, s]
        diffs = [sum(delta(b, s) for b in LIGHT) for s in seeds]
        mid = sum(delta(b, s) for b, s in product((190, 235), seeds))
        wins = sum(d > 0 for d in diffs)
        passed = sum(diffs) >= 384 and wins >= 26 and (a in BLOCKS or a == "random" or mid >= -76)
        print(chosen, "minus", a, sum(diffs), "middle", mid, "wins", wins, "passes", passed)


def report(path, chosen=None):
    seeds = DEV if chosen is None else TEST
    arms = plans(chosen)
    contacts(path, seeds, arms, chosen)
    totals, full = score(path, seeds, arms, chosen)
    if chosen is None:
        best = max((a for a in arms if a != REF), key=totals.get)
        print("selected", best)
        return best
    compare(full, seeds, arms, chosen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_order_light")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    choice = None
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
    for phase in ("development", "confirmation"):
        folder = (args.run or args.report) / phase
        if args.run:
            extra = [] if choice is None else [choice]
            collect(folder, DEV if choice is None else TEST, lambda seed: [
                "--four", "--local", "refinement", "variety", "order-light", str(seed), *extra], args.jobs)
        choice = report(folder, choice)
