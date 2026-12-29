"""Audit motor exploration, delayed covariance and new contacts without image labels."""
import argparse
from collections import Counter
from itertools import product
from math import isfinite
from pathlib import Path
import subprocess
from statistics import median, correlation

from audit import require, rows
from local import HERE, MODEL, CYCLE, collect, pack, resources
from refinement_echo import f32, growth, index

SEEDS = range(22661, 22681)
ARMS = ["dark", "visual8", "visual2", "hidden32", "hidden8", "hidden4", "hidden2",
        "common1", "common2", "common4", "parallel", "directed"]


def run(folder, jobs):
    subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                   cwd=MODEL, check=True)
    collect(folder, SEEDS, lambda s: [
        "--four", "--local", "refinement", "variety", "explore", str(s),
        str((folder/str(s)/"ports.tsv").resolve())], jobs, compact=True)
    pack(folder, SEEDS, "ports.tsv", True)


def draws(seed):
    state = seed ^ 0x7d7ef0026fa3291c
    mask = (1 << 64)-1
    while True:
        state = (state + 0x9e3779b97f4a7c15) & mask
        x = state
        x = ((x ^ (x >> 30)) * 0xbf58476d1ce4e5b9) & mask
        x = ((x ^ (x >> 27)) * 0x94d049bb133111eb) & mask
        yield x ^ (x >> 31)


def pulse(arm, k, hidden, outputs, rng):
    if arm == "dark":
        return ()
    if arm.startswith("visual"):
        return tuple(j for j in range(64) if next(rng) % int(arm[6:]) == 0)
    if arm.startswith(("hidden", "common")):
        d = 8 if arm.startswith("common") else int(arm[6:])
        cells = tuple(x for x in hidden if next(rng) % d == 0)
        return cells + (outputs if arm.startswith("common") else ())
    if arm == "parallel":
        return tuple(x for x in outputs if next(rng) % 4 == 0)
    require(arm == "directed", "unknown arm")
    return (CYCLE[k % 16],)


def parse(s):
    return tuple(map(int, s.split(","))) if s else ()


def recording(path, seeds, arms, file="results.tsv", *, schedule=None, feedback=None):
    ports, hidden, series, winners = {}, {}, {}, {}
    for r in rows(path/"ports.tsv"):
        s = int(r["seed"])
        ins, outs, core = (parse(r[k]) for k in ("inputs", "outputs", "core"))
        require(s not in ports and len(ins) == len(outs) == 4 and len(set(ins + outs)) == 8 and
                len(core) == len(set(core)) == 512 and set(ins+outs) <= set(core), "bad core")
        ports[s] = ins + outs
        hidden[s] = tuple(x for x in core if x not in ports[s])
    require(set(ports) == set(seeds), "missing seed")
    events = iter(rows(path/file))
    for s, a in product(seeds, arms):
        rng = draws(s)
        stream = series[s, a] = []
        chosen = winners[s, a] = Counter()
        mode, length = (a, 32) if schedule is None else schedule[a]
        for k in range(length):
            r = next(events)
            expected = pulse(mode, k, hidden[s], ports[s][4:], rng)
            require((s, a, k, (k+1)*100000, expected) == (
                    int(r["seed"]), r["arm"], int(r["index"]), int(r["end_us"]), parse(r["pulse"])),
                    "wrong exploratory stimulus")
            y = tuple(map(f32, r["y"].split(",")))
            require(len(y) == 4 and all(isfinite(x) and x >= 0 for x in y), "motor observation")
            hi, second = sorted(y, reverse=True)[:2]
            winner = y.index(hi) if f32(hi-second) > f32(1e-5) else None
            returned = winner
            if feedback and winner is not None:
                returned = {"echo": winner, "shift": (winner+1) % 4,
                            "independent": CYCLE[(k+1) % 16]}[feedback[a]]
            require(index(r["emitted"]) == winner and index(r["returned"]) == returned,
                    "unmatched return")
            chosen[winner] += 1
            x = {}
            for pair in filter(bool, r["x"].split(",")):
                i, value = pair.split(":")
                require(int(i) not in x and isfinite(f32(value)) and f32(value) > 0, "source trace")
                x[int(i)] = f32(value)
            stream.append((y, x))
    require(next(events, None) is None, "extra feedback")
    return ports, series, winners


def report(path):
    p, series, winners = recording(path, SEEDS, ARMS)
    links, matches = growth(path, p, series, seeds=SEEDS, conditions=ARMS, file="edges.tsv")
    print("arm emissions distinct covered complete correct strong eligible-for-next-phase")
    for a in ARMS:
        issued = sum(32-winners[s, a][None] for s in SEEDS)
        n = [sum(winners[s, a][i] > 0 for i in range(4)) for s in SEEDS]
        complete = strong = 0
        for s in SEEDS:
            correct = 0
            for i, j in enumerate(p[s][4:]):
                x, w = links[s, a, j]
                correct += x == p[s][i]
                strong += x == p[s][i] and w >= .25
            complete += correct == 4
        print(a, issued, sum(n), n.count(4), complete, matches[a], strong,
              complete >= 16 and matches[a] >= 76)
    print("diagnostic: median motor and echo peaks, weight and correlation among correct links,",
          "misses by silent, no winner and wrong partner")
    for a in ARMS:
        peaks, misses = [], Counter()
        for s in SEEDS:
            for i, j in enumerate(p[s][4:]):
                x, w = links[s, a, j]
                y = [z[i] for z, _ in series[s, a]]
                if x != p[s][i]:
                    misses["silent" if max(y) < f32(1e-5) else
                           "never won" if not winners[s, a][i] else "selection"] += 1
                    continue
                u = [z.get(x, 0.) for _, z in series[s, a]]
                peaks.append((max(y), max(u), w, correlation(u, y)))
        print(a, [round(median(v), 4) for v in zip(*peaks)], dict(misses))
    resources(path, SEEDS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_explore")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        run(args.run, args.jobs)
    report(args.run or args.report)
