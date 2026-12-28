"""Reconstruct local selection and its impact on four simultaneous associations."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from math import isclose, sqrt
from pathlib import Path
from statistics import fmean, median
from struct import pack as encode, unpack
import subprocess

from audit import require, rows
from local import HERE, MODEL, collect, layout, pack
from refinement_order_light import audit_weights, score, LIGHT, BLOCKS

TEST = range(22451, 22491)
ARMS = ["own", "specified", "fit", "choose", "learned", "delay", "random"]


def run(path, jobs):
    subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                   cwd=MODEL, check=True)
    collect(path, TEST, lambda seed: [
        "--four", "--local", "refinement", "variety", "partner", str(seed),
        str((path / str(seed) / "choices.tsv").resolve())], jobs, compact=True)
    pack(path, TEST, "choices.tsv", True)


def f32(x):
    return unpack("f", encode("f", float(x)))[0]


def remeasure(x, y):
    require(len(x) == len(y) == 64, "unexpected duration")
    mx, my = fmean(x), fmean(y)
    q = fmean((a-mx)**2 for a in x) + f32(.01)
    cov = fmean((a-mx)*(b-my) for a, b in zip(x, y))
    return cov/sqrt(q), f32(max(0, min(1, cov/q)))


def selection(path, ports, seeds=TEST):
    pool, series, winners = defaultdict(dict), {}, {}
    anatomies = {}
    for r in rows(path / "choices.tsv"):
        key = s, d, y = tuple(int(r[q]) for q in ("seed", "swap", "target"))
        x = int(r["source"])
        require(y in ports[s][4:] and x != y and x not in pool[key], "unavailable neighbor")
        for i, field in ((x, "x"), (y, "y")):
            z = tuple(map(f32, r[field].split(",")))
            require(series.setdefault((s, d, i), z) == z, "inconsistent later trace")
        score, gain = remeasure(series[s, d, x], series[s, d, y])
        require(isclose(score, float(r["score"]), rel_tol=1e-10, abs_tol=1e-12)
                and gain == f32(r["gain"]), "bad score or gain")
        pool[key][x] = score, gain
        require(r["selected"] in ("0", "1"), "invalid selection")
        if r["selected"] == "1":
            require(key not in winners, "two selected partners")
            winners[key] = x
    require(set(pool) == {(s, d, y) for s, d in product(seeds, range(4)) for y in ports[s][4:]},
            "incomplete candidates")
    n, matched, live = Counter(), Counter(), Counter()
    retained, factors = [], []
    for (s, d, y), choices in pool.items():
        expected = ports[s][ports[s][4:].index(y)]
        require(expected in choices and anatomies.setdefault((s, y), set(choices)) == set(choices),
                "anatomy changed")
        best = min(choices, key=lambda x: (-choices[x][0], x))
        picked = best if choices[best][0] > f32(1e-6) else None
        require(winners.get((s, d, y)) == picked, "unexpected choice")
        count = len(choices)
        n[count] += 1
        matched[count] += picked == expected
        live[sum(v[0] > f32(1e-6) for v in choices.values())] += 1
        if picked is not None:
            factors.append(choices[picked][1])
        retained.append(picked == expected)
    print("available, matched, positive", sorted(n.items()), sorted(matched.items()), sorted(live.items()))
    print("matches", sum(retained), "of", len(retained), "with alternatives", sum(retained)-matched[1],
          "of", len(retained)-n[1], "no selection", live[0])
    if factors:
        print("selected gains min median mean max", min(factors), median(factors), fmean(factors), max(factors))
    # Descriptive only. No port information reaches the Rust choice rule.
    original, peaks, substituted = [], [], []
    for (s, d, y), choices in pool.items():
        expected = ports[s][ports[s][4:].index(y)]
        original.append(choices[expected][1])
        peaks.append(max(series[s, d, expected]))
        x = winners.get((s, d, y))
        if x is not None and x != expected:
            substituted.append(max(series[s, d, x]))
    print("prescribed gain min median mean max", min(original), median(original), fmean(original), max(original))
    print("prescribed peaks min median max", min(peaks), median(peaks), max(peaks))
    print("other peaks", sorted(substituted))
    return sum(retained), pool, winners


def report(path):
    ports, edges = layout(path, TEST, ARMS)
    audit_weights(path, "learned", ports, edges)
    matches, _, winners = selection(path, ports)
    aligned = 0
    for s, d in product(TEST, range(4)):
        ref, random = edges[s, d, "learned"], edges[s, d, "random"]
        require([(j,p) for i,j,p in ref] == [(j,p) for i,j,p in random] and ref != random,
                "unmatched random")
        if all(winners.get((s, d, y)) == x for x, y in zip(ports[s][:4], ports[s][4:])):
            aligned += 1
            require(ref == edges[s, d, "fit"] and edges[s, d, "specified"] == edges[s, d, "choose"],
                    "matched assignment changed contacts")
    print("fully aligned assignments", aligned)
    totals, full = score(path, TEST, ARMS, "learned")
    passed = (matches >= 576 and totals["learned"][0] >= 6144
              and totals["learned"][0] >= totals["specified"][0]-154)
    for arm in [*ARMS, *BLOCKS]:
        if arm == "learned":
            continue
        diffs = [sum(full["learned", b, s] - full[arm, b, s] for b in LIGHT) for s in TEST]
        wins = sum(d > 0 for d in diffs)
        print("learned minus", arm, sum(diffs), "wins", wins, "ties", diffs.count(0))
        if arm in ["random", "delay", *BLOCKS]:
            passed &= sum(diffs) >= 384 and wins >= 26
    print("all criteria", passed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_partner")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        run(args.run, args.jobs)
    report(args.run or args.report)
