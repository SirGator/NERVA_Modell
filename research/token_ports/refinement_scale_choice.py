"""Select one normalization and check every coefficient on untouched graphs."""
from itertools import product
from math import exp, sqrt
from statistics import fmean
from pathlib import Path
import argparse
import subprocess

from audit import require, rows
from local import HERE, MODEL, collect, layout, pack
from refinement_order_light import audit_weights, score, LIGHT, BLOCKS
from refinement_partner import f32, selection

DEV, TEST = range(22491, 22501), range(22501, 22541)
SCALES = ["pool", "trace", "rms", "unit"]
BASE = ["specified", "choose", "learned", "rotate"]


def run(folder, jobs, chosen=None):
    seeds, extra = (DEV, []) if chosen is None else (TEST, [chosen])
    collect(folder, seeds, lambda s: [
        "--four", "--local", "refinement", "variety", "partner", str(s),
        *(str((folder / str(s) / t).resolve()) for t in ("choices.tsv", "scales.tsv")),
        *extra], jobs, compact=True)
    for name in ("choices.tsv", "scales.tsv"):
        pack(folder, seeds, name, True)


def factors(path, ports, winners, pool, arms, chosen):
    maxima = {}
    for r in rows(path / "choices.tsv"):
        if r["selected"] == "1":
            key = tuple(int(r[q]) for q in ("seed", "swap", "target"))
            maxima[key] = max(map(f32, r["x"].split(",")))
    present = set()
    for r in rows(path / "scales.tsv"):
        key = s, d, y = tuple(int(r[q]) for q in ("seed", "swap", "target"))
        arm = r["arm"]
        require((key, arm) not in present and winners[key] == int(r["source"]), "changed partner")
        present.add((key, arm))
        scale = chosen if arm in ("delay", "random") else arm
        neighbors = [(s, d, i) for i in ports[s][4:] if (s, d, i) in winners]
        gains = [pool[k][winners[k]][1] for k in neighbors]
        j = neighbors.index(key)
        expected = gains[j]
        if scale == "pool":
            expected = fmean(gains)
        if scale == "rotate" and len(gains) == 4:
            expected = gains[j-1]
        if scale in ("trace", "rms", "unit") and maxima[key] > 0:
            size = dict(trace=1-exp(-1), rms=sqrt((1-exp(-2))/2), unit=1.)
            expected = min(1., size[scale]/maxima[key])
        require(f32(expected) == f32(r["gain"]), "unexpected normalization")
    require(present == set(product(winners, arms[2:])), "missing coefficient")


def report(path, chosen=None):
    if chosen is None:
        seeds, arms = DEV, BASE+SCALES
    else:
        require(chosen in SCALES, "invalid selection")
        seeds, arms = TEST, BASE+[chosen, "delay", "random"]
    ports, edges = layout(path, seeds, arms)
    audit_weights(path, chosen, ports, edges)
    matches, pool, winners = selection(path, ports, seeds)
    factors(path, ports, winners, pool, arms, chosen)
    if chosen:
        for s, d in product(seeds, range(4)):
            ref, random = edges[s, d, chosen], edges[s, d, "random"]
            require([(j,p) for i,j,p in ref] == [(j,p) for i,j,p in random] and ref != random,
                    "random mismatch")
    weights = {(int(r["seed"]),int(r["swap"]),r["arm"]): r["weights"] for r in rows(path/"edges.tsv")}
    aligned = set(seeds)
    for s, d in product(seeds,range(4)):
        if all(winners.get((s,d,y))==x for x,y in zip(ports[s][:4],ports[s][4:])):
            for table in (edges, weights):
                require(table[s,d,"specified"] == table[s,d,"choose"], "matched control changed")
        else:
            aligned.discard(s)
    totals, full = score(path, seeds, arms, chosen)
    if chosen is None:
        best = max(SCALES, key=totals.get)
        print("selected", best, flush=True)
        return best
    for group in (aligned, set(seeds)-aligned):
        print("all aligned" if group is aligned else "at least one mismatch", len(group),
              {a:sum(full[a,b,s] for b,s in product(LIGHT,group))
               for a in ("specified","choose","learned",chosen)})
    passed = (matches >= 576 and totals[chosen][0] >= 6144
              and totals[chosen][0] >= totals["specified"][0]-154)
    for arm in [*arms, *BLOCKS]:
        if arm == chosen:
            continue
        diffs = [sum(full[chosen,b,s] - full[arm,b,s] for b in LIGHT) for s in seeds]
        wins = sum(d > 0 for d in diffs)
        print(chosen, "minus", arm, sum(diffs), "wins", wins, "ties", diffs.count(0))
        if arm in ["random", "delay", "learned", *BLOCKS]:
            passed &= sum(diffs) >= 384 and wins >= 26
    print("primary", passed, "vs local 1/7", totals[chosen][0] >= totals["choose"][0]-154)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_scale_choice")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    choice = None
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
    for stage in ("development", "confirmation"):
        folder = (args.run or args.report) / stage
        if args.run:
            run(folder, args.jobs, choice)
        choice = report(folder, choice)
