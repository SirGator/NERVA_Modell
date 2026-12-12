"""E9b. Match all archived neural traces, paired backgrounds and physical guest controls."""
import argparse
from collections import Counter
import gzip
import json
import os
from pathlib import Path
from statistics import mean

from observatory import journal
from . import field, mixed
from .audit import require
from .field_score import CONDITIONS, EXTRA, label, load_trace
from .lesson_audit import select
from .mixed_score import GROUPS, INTERVALS, NAMES, scores
from .spacing_score import relative_arrivals
from .transfer_audit import FROZEN, WINDOW, archive


def check_trace(rows,start,phase,table,n,effects):
    """Match choices to motor values and the actual sensory effect to each new choice."""
    for i,r in enumerate(rows):
        net = r["net"]
        a = start+WINDOW*i
        free = phase=="free"
        choice = select(net["drive"],free)
        require(net["start"]==a and net["end"]==a+WINDOW-1 and net["neurons"]==EXTRA+n
                and net["synapses"]==2+3*n+sum(net["edges"]),"wrong time, size or graph")
        require(net["choice"]==choice and r["sent"]==(table[choice] if choice is not None else None)
                and net["consequence"]==effects[r["sent"]],"different motor choice or visual effect")
        if phase=="blind":
            require(all(net[k]==0 for k in FROZEN) and not net["views"][0] and not net["views"][2],
                    "instruction or learning in blind test")
        if free:
            require(net["views"]==[[],[],[]] and r["noise"]["at"]==a+10000
                    and r["noise"]["drive"]==net["drive"] and r["noise"]["choice"]==choice,
                    "invalid free interval")


def check_probe(raw,view,expected):
    require(len(raw)==56 and all(a["cue"]==b["cue"] and a["net"]["views"]==b["net"]["views"]
            for a,b in zip(raw,view,strict=True)),"different sensory test")
    require(scores({r["cue"]:r["sent"] for r in raw})==expected,"incorrect test score")


def physical_match(rows,actual):
    return len(rows)==len(actual) and all(r["sent"]==s["sent"] and r["net"]==s["net"]
            and r.get("noise")==s.get("noise") for r,s in zip(rows,actual,strict=True))


def guest(root,name):
    build = journal.fingerprint(root/"echo-field")
    live,observed = archive(root/"field"/name,build)
    old,previous = archive(root/name,journal.fingerprint(root.parent/"08/echo-space"))
    require(live["parent_journal"]==old["hashes"]["journal.jsonl"] and
            live["seed"]==old["seed"] and live["layout"]==old["layout"] and
            live["hidden"]==field.HIDDEN and live["wiring"]==field.WIRING,"mismatched E9b guest")
    table = "ad" if live["layout"]=="normal" else "da"
    effects = {None:[]}
    for r in observed:
        require(effects.setdefault(r["sent"],r["net"]["consequence"])==r["net"]["consequence"],
                "different effects for same physical response")
    require(set(effects)=={None,"a","d"},"missing calibration")
    probe = [r for r in previous if r["arm"]=="x5" and r["phase"]=="blind"]
    require([r["cue"] for r in probe]==mixed.probes(old["seed"]),"unexpected probe order")
    reference = root/"retention"/name
    before = json.loads((reference/"results.json").read_text())
    require(before["journal"]==old["hashes"]["journal.jsonl"],"wrong background reference")
    free = load_trace(reference,"x5",before["branches"]["x5"]["trace"])
    noise = {d["step"]:relative_arrivals(d["free"]) for d in free[1:]}
    return dict(name=name,build=build,live=live,observed=observed,table=table,effects=effects,
                probe=probe,before=before,noise=noise)


def verify(ref,folder,n,w):
    data = json.loads((folder/"results.json").read_text())
    active = (n,w)==(field.HIDDEN,field.WIRING)
    require(data["seed"]==ref["live"]["seed"] and data["journal"]==ref["before"]["journal"]
            and data["layout"]==ref["live"]["layout"] and data["binary"]==ref["build"]
            and (data["hidden"],data["wiring"])==(n,w) and set(data["branches"])==set(field.ARMS),
            "missing or mismatched condition")
    seen,ends,totals = set(),{None:1},Counter()
    for arm,_,phase,count,parent,child in field.units():
        if phase=="blind":
            continue
        state = data["branches"][arm]
        training = load_trace(folder,arm+"-learn",state["trace"])
        require(len(training)==count and [r["sent"] for r in training]==state["training"]["replies"],
                "unmatched learning branch")
        actual = [r for r in ref["observed"] if r["arm"]==arm and r["phase"]==phase]
        require(len(actual)==count and all(r["net"]["views"]==s["net"]["views"]
                for r,s in zip(actual,training,strict=True)),"sensory input changed")
        if phase=="free":
            require(relative_arrivals(training)==relative_arrivals(actual),"different exploration")
        check_trace(training,ends[parent],phase,ref["table"],n,ref["effects"])
        totals[phase] += count
        seen.add(arm)
        ends[child] = end = ends[parent]+WINDOW*count
        raw = load_trace(folder,arm+"-blind",state["probes"]["0"])
        check_trace(raw,end,"blind",ref["table"],n,ref["effects"])
        check_probe(raw,ref["probe"],state["tests"]["0"])
        totals["blind"] += len(raw)
        if active:
            require(physical_match(training,actual) and data["checkpoints"][arm]==ref["live"]["checkpoints"][arm],
                    "learning trajectory differs from physical recording")
            totals["matched"] += count
            if arm in mixed.ARMS:
                actual = [r for r in ref["observed"] if r["arm"]==arm and r["phase"]=="blind"]
                require(physical_match(raw,actual),"frozen trajectory differs from recording")
                totals["matched"] += len(raw)
        if arm not in mixed.ARMS:
            continue
        last = 0
        for stop in INTERVALS:
            key = f"{arm}-{stop}"
            seen.add(key)
            record = load_trace(folder,key,state["probes"][str(stop)])
            actions = record["free"]
            require(len(actions)==stop-last and relative_arrivals(actions)==ref["noise"][stop],
                    "wrong interval length or unmatched background")
            check_trace(actions,end+last*WINDOW,"free",ref["table"],n,ref["effects"])
            check_trace(record["blind"],end+stop*WINDOW,"blind",ref["table"],n,ref["effects"])
            check_probe(record["blind"],ref["probe"],state["tests"][str(stop)])
            totals["free"] += len(actions)
            totals["blind"] += len(record["blind"])
            last = stop
        if n==0:
            control = ref["before"]["branches"][arm]["tests"]
            totals["clock_differences"] += sum(a!=control[t]["replies"][cue]
                for t,v in state["tests"].items() for cue,a in v["replies"].items())
    require(set(data["checkpoints"])==seen and all(journal.fingerprint(folder/(k+".nvm"))==v
            for k,v in data["checkpoints"].items()),"missing or changed state")
    require(totals["matched"]==(len(ref["observed"]) if active else 0),"incomplete live verification")
    return data,totals


def outcome(tests,controls):
    require(tests and len(tests)==len(controls),"unpaired test results")
    points = [t["new"] for t in tests]
    diff = [t["new"]-control["new"] for t,control in zip(tests,controls,strict=True)]
    return dict(cases=len(tests),minimum=min(points),maximum=max(points),mean=mean(points),
                delta=mean(diff),better=sum(d>0 for d in diff),equal=diff.count(0),worse=sum(d<0 for d in diff),
                hits={k:sum(t["hits"][k] for t in tests) for k in GROUPS},complete=all(t["complete"] for t in tests),
                correct_pair=sum(t["replies"]["x"]=="a" and t["replies"]["xx"]=="d" for t in tests))


def summarize(matrix):
    require(set(matrix)=={(name,n,w) for name in NAMES for n,w in CONDITIONS},"incomplete matrix")
    summary = {}
    for n in field.WIDTHS:
        matched = [(data,matrix[name,0,0]) for (name,size,w),data in matrix.items() if size==n]
        stages = {}
        for stage,arms in (("base",["base"]),("wrong",["wrong"]),("0",["x0","y0"]),
                           ("5",["x5","y5"]),("12",["x12","y12"])):
            intervals = (0,*INTERVALS) if stage in ("5","12") else (0,)
            stages[stage] = {}
            for step in intervals:
                pairs = [(r["branches"][a]["tests"][str(step)],control["branches"][a]["tests"][str(step)])
                         for r,control in matched for a in arms]
                stages[stage][str(step)] = outcome(*zip(*pairs,strict=True))
        summary[str(n)] = stages
    return summary


def check(root):
    matrix,totals = {},Counter()
    for name in NAMES:
        ref = guest(root,name)
        for n,w in CONDITIONS:
            data,counts = verify(ref,root/"scale"/name/label(n,w),n,w)
            matrix[name,n,w] = data
            totals.update(counts)
    return dict(totals=totals,summary=summarize(matrix))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,help="private 09 archive")
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    result = check(args.root.resolve())
    with args.out.open("x") as stream:
        print(journal.compact(result),file=stream)
    print(result["totals"])
