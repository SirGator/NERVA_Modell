"""Determine when a pre-existing symbol-to-output connection is needed."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from statistics import fmean
from pathlib import Path
import subprocess

from audit import require, rows
from local import HERE, MODEL, collect, layout, pack
from refinement_order_light import audit_weights, score, LIGHT, BLOCKS
from refinement_partner import f32, remeasure

SEEDS = range(22581, 22621)
ARMS = ["full", "test", "practice", "early", "paired", "own", "random"]
EXTRA = ["state.tsv", "choices.tsv", "silent.tsv"]


def run(folder, jobs):
    subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                   cwd=MODEL, check=True)
    collect(folder, SEEDS, lambda s: [
        "--four", "--local", "refinement", "variety", "bridge", str(s),
        *(str((folder/str(s)/t).resolve()) for t in EXTRA)], jobs, compact=True)
    for name in EXTRA:
        pack(folder, SEEDS, name, True)


def anatomy(path, ports, seeds):
    assigned = {}
    groups = defaultdict(dict)
    for r in rows(path/"state.tsv"):
        s,d,edge,x,y = (int(r[k]) for k in ("seed","swap","edge","source","target"))
        arm = r["arm"]
        require((x,y) in zip(ports[s][:4],ports[s][4:]), "wrong direction")
        require(assigned.setdefault((s,edge),(x,y))==(x,y), "rebound bridge")
        group = groups[s,d,arm]
        require(edge not in group and int(r["enabled"]) == int(arm not in ("practice","test")),
                "blocked at the wrong time")
        cancelled, w = int(r["cancelled"]), float(r["weight"])
        require(cancelled>=0 and (not cancelled or arm in ("practice","test")),
                "unexpected cancellations")
        require(w>=0 and (arm in ("start","full","test","practice") or w==0.), "silent drive")
        group[edge] = w,cancelled
    require(set(groups)==set(product(seeds,range(4),["start","silent",*ARMS])), "timing archive")
    total = Counter()
    for s,d in product(seeds,range(4)):
        start = groups[s,d,"start"]
        require(start==groups[s,0,"start"], "initial state differs across shifts")
        expected = set(zip(ports[s][:4],ports[s][4:]))
        require({assigned[s,e] for e,(w,_) in start.items() if w>=.25} == expected,
                "not every pair has a strong synapse")
        for a in ["silent", *ARMS]:
            state = groups[s,d,a]
            require(set(state)==set(start),"missing bridge")
            cancels = {k for w,k in state.values()}
            require(len(cancels)==1,"cancellation mismatch")
            total[a] += cancels.pop()
            if a in ("practice","test"):
                require(all(w==groups[s,d,"full"][e][0]<=start[e][0] for e,(w,_) in state.items()),
                        "blocking changed the weights")
    print("original directions",len(assigned), "cancelled at block",dict(total))


def sources(path, ports, seeds, name):
    signals = {}
    scores = defaultdict(dict)
    selected = {}
    for r in rows(path/name):
        key = s,d,y = tuple(int(r[q]) for q in ("seed","swap","target"))
        x = int(r["source"])
        require(x!=y and x not in scores[key] and y in ports[s][4:], "bad local candidate")
        for i,k in ((x,"x"),(y,"y")):
            z=tuple(map(f32,r[k].split(",")))
            require(signals.setdefault((s,d,i), z) == z, "competing traces")
        a,b = signals[s,d,x],signals[s,d,y]
        norm, gain=remeasure(a,b)
        require(abs(norm-float(r["score"]))<=1e-10 and f32(r["gain"])==gain,"bad gain")
        ma,mb = fmean(a),fmean(b)
        cov=fmean((u-ma)*(v-mb) for u,v in zip(a,b))
        scores[key][x] = cov if norm>f32(1e-6) else None
        require(r["selected"] in ("0","1"),"invalid choice flag")
        if r["selected"]=="1":
            require(key not in selected,"multiple selection")
            selected[key]=x
    require(set(scores)=={(s,d,y) for s,d in product(seeds,range(4)) for y in ports[s][4:]},
            "missing outputs")
    matches=0
    for (s,d,y), options in scores.items():
        paired=ports[s][ports[s][4:].index(y)]
        possible=[x for x,v in options.items() if v is not None]
        best=min(possible, key=lambda x:(-options[x],x),default=None)
        require(paired in options and selected.get((s,d,y))==best,"wrong candidate or ranking")
        matches += best==paired
    print(name, "match",matches,"of",len(scores),"own fallback",len(scores)-len(selected))
    return {k:set(v) for k,v in scores.items()}


def report(path):
    p, e=layout(path,SEEDS,ARMS)
    audit_weights(path,"paired",p,e,allow_silent_outputs=("early","own"))
    untouched=Counter()
    for (s,d,a),links in e.items():
        untouched[a] += len(set(p[s][4:]) - {j for i,j,sign in links})
    print("receivers with no new contact",dict(untouched))
    anatomy(path,p,SEEDS)
    require(sources(path,p,SEEDS,"choices.tsv")==sources(path,p,SEEDS,"silent.tsv"), "changed anatomy")
    weights={(int(r["seed"]),int(r["swap"]),r["arm"]):r["weights"] for r in rows(path/"edges.tsv")}
    for s,d in product(SEEDS,range(4)):
        require(e[s,d,"full"]==e[s,d,"test"]==e[s,d,"practice"] and
                weights[s,d,"full"]==weights[s,d,"test"],"intervention changed the past")
        ref,random=e[s,d,"paired"],e[s,d,"random"]
        require(ref!=random and [(j,p) for i,j,p in ref]==[(j,p) for i,j,p in random],"random change")
    _, full=score(path,SEEDS,ARMS,"paired")
    for a,arms in [("full",["test","practice","early"]), ("test",["practice"]),
                   ("practice",["early"]), ("paired",["early","own","random",*BLOCKS])]:
        for b in arms:
            diffs=[sum(full[a,i,s]-full[b,i,s] for i in LIGHT) for s in SEEDS]
            wins=sum(d>0 for d in diffs)
            print(a,"minus",b,sum(diffs),"wins",wins,"ties",diffs.count(0),
                  "passes",sum(diffs)>=384 and wins>=26)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path)
    parser.add_argument("--report",type=Path,default=HERE/"refinement_bridge")
    parser.add_argument("--jobs",type=int,default=4)
    args=parser.parse_args()
    if args.run:
        run(args.run,args.jobs)
    report(args.run or args.report)
