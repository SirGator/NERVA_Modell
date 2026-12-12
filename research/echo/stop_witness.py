"""E9f post hoc. Follow the actual evidence for stopping from the first choice to the frozen test."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

from observatory import journal
from . import field_audit, lesson_audit, marker_compare, mixed_audit, mixed_score
from . import stop_audit, stop_birth, stop_compare
from .audit import require
from .command_audit import update
from .transfer_audit import WINDOW


def impulses(row,lead):
    """Express pre-choice spikes relative to the cue, independent of the absolute clock."""
    net = row["net"]
    onset = net["start"]+lead
    early = sorted((t-onset,s) for t,s in net["spikes"] if t<=onset+320)
    require(early and len({s for _,s in early})==len(early)
            and all((dt==0 and 0<=s<field_audit.COPY) or (dt==10 and s>=field_audit.EXTRA)
                    for dt,s in early),"not an isolated exercise cue")
    return early


def readout(early,edges,table):
    """Read the recorded projection analytically, without stepping either simulator."""
    require(table in ("ad","da"),"unexpected motor layout")
    drives = {}
    for p,key in enumerate(table):
        incoming = defaultdict(list)
        for t,cell in early:
            if (cell,p) in edges:
                incoming[t+10].append(edges[cell,p])
        drives[key] = lesson_audit.potential(incoming,320)
    return dict(**drives,margin=drives["a"]-drives["d"])


def verify_drive(sample,row,table):
    require([sample[key] for key in table]==row["net"]["drive"],"wrong drive for witness")


def deposits(early,before,state,table,rows,start):
    """Partition changed drive into the first settled pending pair and any later change."""
    groups = defaultdict(list)
    for lag,cell in early:
        for port,key in enumerate(table):
            edge = cell,port
            old = before.edges.get(edge,0.)
            new = state.edges.get(edge,0.)
            first = old
            factor = math.exp((lag+10-320)/300)
            route = "direct" if lag==0 else "field"
            if edge in before.pending:
                timestamp,confirmed = before.pending[edge]
                first = update(old,confirmed)
                step = (timestamp-start)//WINDOW+1
                if first!=old:
                    groups[key,route,step,confirmed].append((first-old)*factor)
            if new!=first:
                groups[key,route,None,None].append((new-first)*factor)
    records = []
    for (key,route,step,confirmed),terms in groups.items():
        event = rows[step-1] if step and step>0 else None
        if event and confirmed:
            require(event["sent"]==key,"confirmed source does not match the previous action")
        records.append(dict(key=key,route=route,step=step,confirmed=confirmed,count=len(terms),
                            cue=event["cue"] if event else None,delta=math.fsum(terms)))
    return records


def witness(state,trace,table):
    rows = trace["history"]
    plan = stop_audit.roles("S",rows)
    if not stop_audit.mastered(plan,rows):
        return None
    last = {}
    for r,role in zip(rows,plan,strict=True):
        if role["role"]=="first":
            if r["sent"]==role["expected"]:
                last[role["cue"]] = r["j"]
            else:
                last.clear()
    require(set(last)==set(stop_compare.TRAINED),"incomplete final set")
    blind = {r["cue"]:r for r in trace["retention"][0]["blind"]}
    series = {}
    start = state.end+1
    for j,r in enumerate(rows):
        before = None
        if last.get(r["cue"])==j:
            before = marker_compare.copy_state(state)
            cue = r["cue"]
            require(r["feedback"] is None and r["example"] is None,"aided attempt")
            early = impulses(r,1200)
            require(early==impulses(blind[cue],300),"different evidence at test")
            sample = readout(early,state.edges,table)
            verify_drive(sample,r,table)
            series[cue] = dict(step=j+1,choice=r["sent"],blind=blind[cue]["sent"],early=early,
                               before=sample,after=[])
        # Reconstruct only the real plastic trajectory. A diagnostic never generates an event.
        state.advance(r["net"])
        for entry in series.values():
            sample = readout(entry["early"],state.edges,table)
            entry["after"].append(dict(step=j+1,observed=r["cue"],**sample))
        if before is not None:
            entry = series[r["cue"]]
            changes = deposits(entry["early"],before,state,table,rows,start)
            error = max(abs(entry["after"][0][k]-entry["before"][k]-
                            math.fsum(t["delta"] for t in changes if t["key"]==k)) for k in table)
            require(error<0.0002,"voltage decomposition discrepancy")
            entry.update(changes=changes,error=error)
    for cue,entry in series.items():
        verify_drive(entry["after"][-1],blind[cue],table)
        entry["sources"] = len(entry.pop("early"))
    return series


def measure(lab,name,pair):
    folder = lab/"09/stop/scale"/name/stop_birth.label(*pair)
    path = folder/"results.json"
    data = json.loads(path.read_text())
    _,sha,state = stop_audit.history(lab,name,pair)
    branch = data["branches"]["S"]
    require(data["initial"]==sha==branch["initial"] and data["seed"]==int(name[:4])
            and (data["hidden"],data["wiring"])==pair,"unmatched witness")
    trace = marker_compare.load(folder/"S.json.gz",branch["trace"])
    series = witness(state,trace,"ad" if name=="7811-normal" else "da")
    require((series is not None)==branch["mastery"],"different stopping event")
    return dict(name=name,pair=pair,source=journal.fingerprint(path),series=series)


def report(cases):
    totals = Counter()
    for case in cases:
        for cue,r in (case["series"] or {}).items():
            require(r["choice"]==mixed_audit.expected(cue),"incorrect training witness")
            totals["witnesses"] += 1
            if r["choice"]!=r["blind"]:
                totals["reversed"] += 1
                first = r["after"][0]["margin"]
                totals["after_own_window"] += int(first*(1 if r["choice"]=="a" else -1)<=0)
    return dict(cases=cases,totals=totals)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    args = parser.parse_args()
    cases = [measure(args.lab.resolve(),name,pair) for name in mixed_score.NAMES for pair in stop_birth.PAIRS]
    print(journal.compact(report(cases)))
