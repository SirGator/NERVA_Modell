"""E12 post hoc. Account for measured readouts of adjacent and separated character pairs.

All sets contain observed pre-choice events. Their weighted sums explain a
given frozen readout. They are not evaluations of a network with cells removed.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path
from statistics import fmean

from observatory import journal
from . import contrast_audit, field_audit as field, lesson_audit, marker_compare, mixed_score
from . import revision_onset, stop_birth, stop_witness, weave_audit
from .audit import require
from .transfer_audit import FROZEN, WINDOW

LETTERS = "cfns"
PAIRS = tuple(a+b for a in LETTERS for b in LETTERS)
# Index the short controls by left edge, unpadded glyph and right edge.
SHORT = ("{} ","{}"," {}")
WIDE = ("{}  "," {} ","  {}")
SINGLES = tuple(p.format(c) for p in SHORT+WIDE for c in LETTERS)
SPACED = tuple(" ".join(pair) for pair in PAIRS)
CUES = SINGLES+PAIRS+SPACED
PATHS = ("sensor","field")
CLASSES = dict(adjacent=PAIRS,spaced=SPACED,short=SINGLES[:12],wide=SINGLES[12:])


def contribution(events,edges,table):
    """Report unrounded contributions in physical key order at the +620 us readout."""
    require(table in ("ad","da"),"unknown motor mapping")
    groups = {}
    for delay,path in ((0,"sensor"),(10,"field")):
        cells = [s for dt,s in events if dt==delay]
        weights = {k:[edges[s,p] for s in cells if (s,p) in edges] for p,k in enumerate(table)}
        # The cue is at +300. Final propagation takes another 10 us.
        potentials = {k:math.fsum(w)*math.exp((delay-310)/300) for k,w in weights.items()}
        groups[path] = dict(n=len(cells),connected={k:len(w) for k,w in weights.items()},
                            margin=potentials["d"]-potentials["a"],**potentials)
    require(sum(v["n"] for v in groups.values())==len(events),"unexpected arrival time")
    return dict(**groups,margin=math.fsum(x["margin"] for x in groups.values()))


def readout(row,start,state,table,carry):
    net = row["net"]
    early = frozenset(stop_witness.impulses(row,300))
    require((net["start"],net["end"])==(start,start+WINDOW-1) and all(net[k]==0 for k in FROZEN)
            and net["views"]==[[],net["active"],[]]
            and sorted(s for t,s in early if not t)==net["active"]
            and all(s<net["neurons"] for _,s in early),"unexpected frozen trial")
    physical = dict(row,phase="blind",i=start,port=net["choice"])
    lesson_audit.verify_motor(physical,table)
    # This recomputes the original binary32 readout from the pre-existing
    # graph and measured spikes, including any residual free current.
    field.motor(physical,state.edges,carry)
    drive = dict(zip(table,net["drive"],strict=True))
    prior = {key:math.fsum(w*math.exp((t-start-620)/300) for p,t,w in carry if p==port)
             for port,key in enumerate(table)}
    parts = contribution(early,state.edges,table)
    error = {k:drive[k]-math.fsum([prior[k],parts["sensor"][k],parts["field"][k]]) for k in table}
    require(all(abs(error[k])<1e-6*max(1.,drive[k]) for k in table),"large attribution residual")
    return early,dict(sent=row["sent"],drive=drive,margin=drive["d"]-drive["a"],
                      prior=prior,rounding=error,paths=parts)


def difference(left,right,events,observations,state,table):
    old,new = events[left],events[right]
    x,y = observations[left],observations[right]
    common,lost,gained = (contribution(s,state.edges,table) for s in (old&new,old-new,new-old))
    delta = y["margin"]-x["margin"]
    terms = {path:gained[path]["margin"]-lost[path]["margin"] for path in PATHS}
    for key in ("prior","rounding"):
        terms[key] = (y[key]["d"]-y[key]["a"])-(x[key]["d"]-x[key]["a"])
    require(abs(delta-math.fsum(terms.values()))<1e-9 and
            abs(x["paths"]["margin"]-common["margin"]-lost["margin"])<1e-9 and
            abs(y["paths"]["margin"]-common["margin"]-gained["margin"])<1e-9,
            "nonadditive impulse partition")
    return dict(left=left,right=right,old=x["sent"],new=y["sent"],old_margin=x["margin"],
                new_margin=y["margin"],change=delta,terms=terms,common=common,lost=lost,gained=gained)


def compare(stage,state,table,carry,rows,view,answers,patterns):
    require([r["cue"] for r in rows]==view and len(rows)==len(set(view))==72 and
            {r["cue"]:r["sent"] for r in rows}==answers,"different blind series")
    observations = {}
    for i,r in enumerate(rows):
        events,item = readout(r,state.end+1+i*WINDOW,state,table,carry if i==0 else [])
        cue = r["cue"]
        require(patterns.setdefault(cue,events)==events,"different pre-choice evidence in B and J")
        if cue in CUES:
            observations[cue] = item
    require(set(observations)==set(CUES),"missing position control")
    def compare_cues(left,right):
        return difference(left,right,patterns,observations,state,table)
    # The full 3 by 3 matrix avoids assuming which position corresponds
    # to the unpadded one-column item. Counts in different cells overlap.
    singles = {f"{i}-{j}":[compare_cues(p.format(c),q.format(c)) for c in LETTERS]
               for i,p in enumerate(SHORT) for j,q in enumerate(WIDE)}
    all_single = set().union(*(patterns[f.format(c)] for f in WIDE for c in LETTERS))
    pairs = []
    for ab,spaced in zip(PAIRS,SPACED,strict=True):
        a,b = ab
        pair = compare_cues(ab,spaced)
        fired = patterns[spaced]
        one = patterns[a+"  "] | patterns["  "+b]
        for tag,pool in (("matching",one),("any",all_single)):
            pair[tag+"_single"] = contribution(fired&pool,state.edges,table)
            pair[tag+"_other"] = contribution(fired-pool,state.edges,table)
            require(abs(pair[tag+"_single"]["margin"]+pair[tag+"_other"]["margin"]-
                        observations[spaced]["paths"]["margin"])<1e-9,"incomplete single controls")
        pairs.append(pair)
    return dict(stage=stage,observations=observations,pairs=pairs,singles=singles)


def measure(task):
    lab,name,pair,verified = task
    folder = lab/"12/scale"/name/stop_birth.label(*pair)
    path = folder/"results.json"
    stats = json.loads(path.read_text())
    seed = int(name[:4])
    table = "ad" if seed==7811 else "da"
    state,residual,sha,parent,_ = contrast_audit.history(lab,name,pair)
    branch = stats["branches"]["J"]
    require((stats["seed"],stats["hidden"],stats["wiring"])==(seed,*pair) and
            (sha,parent)==(stats["initial"],stats["source"]) and verified==journal.fingerprint(path)
            and branch["state"]==journal.fingerprint(folder/"J.nvm"),"changed E12 history or checkpoint")
    before = marker_compare.load(folder/"B.json.gz",stats["trace"])
    data = marker_compare.load(folder/"J.json.gz",branch["trace"])
    view = weave_audit.probes(seed)
    patterns = {}
    b = compare("B",state,table,residual,before,view,stats["baseline"]["replies"],patterns)
    require(weave_audit.examples("J",data["history"])==branch["mask"],"different J instruction")
    for item in data["history"]:
        residual = revision_onset.advance(state,item,table,"lesson",residual)
    j = compare("J",state,table,residual,data["blind"],view,branch["tests"]["0"]["replies"],patterns)
    need = {k:patterns[k] for k in CUES}
    sensor = {k:sorted(s for t,s in v if not t) for k,v in need.items()}
    hidden = {k:sorted(s for t,s in v if t) for k,v in need.items()}
    return dict(seed=seed,hidden=pair[0],wiring=pair[1],table=table,source=verified,
                initial=sha,checkpoint=branch["state"],sensor=sensor,field=hidden,
                distinct={k:len(set(map(tuple,v.values()))) for k,v in (("sensor",sensor),("field",hidden))},
                stages=dict(B=b,J=j))


def span(values):
    values = list(values)
    return dict(mean=fmean(values),min=min(values),max=max(values))


def signs(values):
    values = list(values)
    return dict(a=sum(x<0 for x in values),d=sum(x>0 for x in values),ties=values.count(0),**span(values))


def group(rows,path):
    values = [r[path] for r in rows]
    return dict(margin=signs(v["margin"] for v in values),
                **{k:dict(n=span(v[k]["n"] for v in values),margin=signs(v[k]["margin"] for v in values),
                          connected={c:span(v[k]["connected"][c] for v in values) for c in "ad"}) for k in PATHS})


def paired(rows):
    if not rows:
        return dict(n=0)
    names = ("common","lost","gained","matching_single","matching_other","any_single","any_other")
    return dict(n=len(rows),answers=Counter((r["old"] or "-")+(r["new"] or "-") for r in rows),
                old_margin=signs(r["old_margin"] for r in rows),new_margin=signs(r["new_margin"] for r in rows),
                change=signs(r["change"] for r in rows),
                terms={k:signs(r["terms"][k] for r in rows) for k in rows[0]["terms"]},
                **{k:group(rows,k) for k in names if k in rows[0]})


def summary(cases,stage):
    stages = [c["stages"][stage] for c in cases]
    pairs = [p for v in stages for p in v["pairs"]]
    return dict(pairs=paired(pairs),previously_correct=paired([p for p in pairs if p["old"]=="d"]),
                equal=paired([p for p in pairs if p["left"][0]==p["left"][1]]),
                different=paired([p for p in pairs if p["left"][0]!=p["left"][1]]),
                singles={k:paired([p for v in stages for p in v["singles"][k]]) for k in stages[0]["singles"]},
                classes={name:group([v["observations"][c] for v in stages for c in cues],"paths")
                         for name,cues in CLASSES.items()})


def transitions(cases,cues):
    """Same recorded cue and same presynaptic events, before and after instruction."""
    rows = []
    for case in cases:
        for cue in cues:
            x,y = (case["stages"][k]["observations"][cue] for k in ("B","J"))
            terms = {p:y["paths"][p]["margin"]-x["paths"][p]["margin"] for p in PATHS}
            for key in ("prior","rounding"):
                terms[key] = (y[key]["d"]-y[key]["a"])-(x[key]["d"]-x[key]["a"])
            delta = y["margin"]-x["margin"]
            require(abs(delta-math.fsum(terms.values()))<1e-9,"nonadditive change across stages")
            rows.append(dict(old=x["sent"],new=y["sent"],old_margin=x["margin"],
                             new_margin=y["margin"],change=delta,terms=terms))
    return paired(rows)


def report(lab):
    comparison = lab/"12/comparison.json"
    verified = {(r["seed"],r["hidden"],r["wiring"]):r["source"]
                for r in json.loads(comparison.read_text())["cases"]}
    tasks = [(lab,n,p,verified[int(n[:4]),*p]) for n in mixed_score.NAMES for p in stop_birth.PAIRS]
    with ProcessPoolExecutor(max_workers=4) as pool:
        cases = list(pool.map(measure,tasks))
    error = max(abs(e) for case in cases for stage in case["stages"].values()
                for r in stage["observations"].values() for e in r["rounding"].values())
    def both(items):
        return {key:summary(items,key) for key in ("B","J")}
    return dict(post_hoc=True,comparison=journal.fingerprint(comparison),margin="d minus a",
                units="microseconds from window start",arrivals=dict(sensor=310,field=320),readout=620,
                patterns=dict(short=SHORT,wide=WIDE),verified_motor_values=2*72*2*len(cases),
                attributed_motor_values=2*len(CUES)*2*len(cases),max_rounding_error=error,
                transitions={k:transitions(cases,v) for k,v in CLASSES.items()},
                overall=both(cases),by_size={n:both([c for c in cases if c["hidden"]==n])
                for n in sorted({p[0] for p in stop_birth.PAIRS})},cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    args = parser.parse_args()
    print(journal.compact(report(args.lab.resolve())))
