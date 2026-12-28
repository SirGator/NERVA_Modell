"""Verify every initial and retained rank, gain, contact layout and probe."""
import argparse
from collections import Counter
from itertools import product
from math import exp, isclose, sqrt
from pathlib import Path
from statistics import fmean
import subprocess

from audit import require, rows
from local import HERE, MODEL, collect, layout, pack
from refinement_order_light import audit_weights, score, LIGHT, BLOCKS
from refinement_partner import f32, selection

SEEDS = range(22541, 22581)
ARMS = ["specified", "paired-rms", "rms", "cov", "weighted", "retained", "strength", "delay", "random"]
EXTRA = ["choices.tsv", "scales.tsv", "strengths.tsv"]


def run(folder, jobs):
    subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                   cwd=MODEL, check=True)
    collect(folder, SEEDS, lambda s: [
        "--four", "--local", "refinement", "variety", "partner", str(s),
        *(str((folder/str(s)/t).resolve()) for t in EXTRA), "current"], jobs, compact=True)
    for name in EXTRA:
        pack(folder, SEEDS, name, True)


def verify_ranks(path, ports, pool, base, seeds):
    observed, peaks, strength, anatomy = {}, {}, {}, {}
    for r in rows(path/"choices.tsv"):
        key = tuple(int(r[q]) for q in ("seed","swap","target","source"))
        a,b = [list(map(f32,r[k].split(","))) for k in ("x","y")]
        mx,my = fmean(a),fmean(b)
        observed[key] = fmean((x-mx)*(y-my) for x,y in zip(a,b))
        peaks[key] = max(a)
    for r in rows(path/"strengths.tsv"):
        key = s,d,y,x = tuple(int(r[q]) for q in ("seed","swap","target","source"))
        w0,w1 = float(r["before"]), float(r["after"])
        require(0 <= w1 <= w0 and anatomy.setdefault((s,y,x),w0) == w0, "weight trajectory")
        require(key not in strength and isclose(observed[key],float(r["cov"]),abs_tol=1e-12,rel_tol=1e-10),
                "bad covariance")
        strength[key] = w0,w1
    require(set(strength)==set(observed), "missing strengths")
    expected = {}
    matched, rejected = Counter(), Counter()
    for k,options in pool.items():
        s,d,y = k
        paired = ports[s][ports[s][4:].index(y)]
        require(strength[*k,paired][0] >= .25, "missing strong initial link")
        valid = [x for x in options if options[x][0] > f32(1e-6)]
        for arm in ARMS[1:]:
            method = "weighted" if arm in ("delay","random") else arm
            def rank(x):
                cov = observed[*k,x]
                a,b = strength[*k,x]
                return dict(cov=cov, weighted=a*cov, retained=b*cov, strength=a)[method]
            if method == "paired-rms":
                chosen = paired
            elif method == "rms":
                chosen = base.get(k)
            else:
                chosen = min(valid,key=lambda x:(-rank(x),x),default=None)
            if chosen is None:
                rejected[arm] += 1
                continue
            matched[arm] += chosen == paired
            peak = peaks[*k,chosen]
            scale = min(1.,sqrt((1-exp(-2))/2)/peak) if peak>0 else options[chosen][1]
            expected[*k,arm] = chosen,f32(scale)
    for r in rows(path/"scales.tsv"):
        key = (*(int(r[q]) for q in ("seed","swap","target")),r["arm"])
        require(expected.pop(key,None)==(int(r["source"]),f32(r["gain"])), "incorrect rank or gain")
    require(not expected, "missing selection")
    require(matched["paired-rms"]==16*len(seeds), "incomplete positive control")
    print("identity", dict(matched), "fallback", dict(rejected))
    return matched


def report(path):
    ports, edges = layout(path,SEEDS,ARMS)
    audit_weights(path,"weighted",ports,edges)
    _, pool, winners = selection(path,ports,SEEDS)
    counts = verify_ranks(path,ports,pool,winners,SEEDS)
    # When all partners agree, the contact list, weights and all four
    # responses at each light level must agree as well.
    same = [a for a in ("rms","cov","weighted","retained","strength") if counts[a]==len(SEEDS)*16]
    weights = {(int(r["seed"]),int(r["swap"]),r["arm"]): r["weights"] for r in rows(path/"edges.tsv")}
    for s,d,a in product(SEEDS,range(4),same):
        for table in (weights,edges):
            require(table[s,d,a] == table[s,d,"paired-rms"], "different training despite identical pairing")
    for r in rows(path/"results.tsv"):
        if r["arm"]=="paired-rms":
            if r["index"]=="0" and r["light"]=="160":
                probes={}
            probes[r["index"],r["light"]] = r
        elif r["arm"] in same:
            require(r==dict(probes[r["index"],r["light"]],arm=r["arm"]), "different trajectory")
    for s, d in product(SEEDS,range(4)):
        ref, random = edges[s,d,"weighted"],edges[s,d,"random"]
        require([(j,p) for i,j,p in ref] == [(j,p) for i,j,p in random] and ref != random,
                "random mismatch")
    totals, full = score(path,SEEDS,ARMS,"weighted")
    passed = (counts["weighted"]>=630 and 2*(640-counts["weighted"]) <= 640-counts["rms"]
              and totals["weighted"][0]>=6144 and totals["weighted"][0]>=totals["paired-rms"][0]-154
              and totals["weighted"][0]>=totals["rms"][0]+154)
    for arm in [*ARMS,*BLOCKS]:
        if arm == "weighted":
            continue
        diffs = [sum(full["weighted",b,s]-full[arm,b,s] for b in LIGHT) for s in SEEDS]
        wins = sum(d>0 for d in diffs)
        print("weighted minus", arm, sum(diffs), "wins", wins, "ties", diffs.count(0))
        if arm in ["random","delay",*BLOCKS]:
            passed &= sum(diffs)>=384 and wins>=26
    print("primary", passed, "vs 1/7", totals["weighted"][0]>=totals["specified"][0]-154)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_partner_current")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        run(args.run,args.jobs)
    report(args.run or args.report)
