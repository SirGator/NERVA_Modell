"""E14 follow-up. Blind copies after each recorded exercise, strictly outside the teaching path."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import field_audit, marker_compare, mixed_audit, mixed_score, span_audit as audit, span_score
from .audit import require
from .lesson import process
from .lesson_score import Replay
from .transfer_audit import WINDOW

ARMS = ("H","D","N","L")


def exercises(seed):
    view = [c for c in audit.probes(seed) if c in audit.TRAIN]
    require(len(view)==len(set(view))==12,"missing practice image")
    return view


def score(rows,view):
    require([r["cue"] for r in rows]==view,"wrong practice order")
    return {r["cue"]:r["sent"] for r in rows}


def path_metrics(replies,history):
    require(len(replies)==25 and all(set(row)==set(audit.TRAIN) for row in replies),
            "incomplete practice trajectories")
    first = {}
    stats = []
    for cue in audit.TRAIN:
        target = mixed_audit.expected(cue)
        hits = [row[cue]==target for row in replies]
        changes = [i for i in range(1,len(hits)) if hits[i]!=hits[i-1]]
        first[cue] = dict(start=hits[0],end=hits[-1],changes=changes,
                          last_recovery=changes[-1] if changes and hits[-1] else None)
    for j,item in enumerate(history):
        cue = item["cue"]
        target = mixed_audit.expected(cue)
        before,after = replies[j][cue],replies[j+1][cue]
        if item["example"] is None:
            require(item["sent"]==before,"unaided training answer differs from pre-exercise probe")
        stats.append(dict(step=j+1,cue=cue,correct=target,example=item["example"],sent=item["sent"],
                          before=before,after=after,own_gain=before!=target==after,own_loss=before==target!=after,
                          total=sum(replies[j+1][c]==mixed_audit.expected(c) for c in audit.TRAIN)))
    return dict(cues=first,steps=stats)


def fork(rec,texts,check,run,state,source,view):
    """The test receives the 12 cues alone and leaves no state to resume."""
    rows = []
    with run(rec.binary,source,"blind") as (decide,observe,_):
        for j,cue in enumerate(view):
            sent,net = Replay.step(rec,decide,observe,[texts[s] for s in ("","",cue,cue)])
            item = dict(cue=cue,sent=sent,net=net)
            check.packet(item,state,"blind",state.end+1+j*WINDOW,[],sent)
            rows.append(item)
    return rows


def matches(full,subset):
    """Filtering the 80 probes changes their absolute times. Compare decisions, currents and spikes."""
    by_cue = {r["cue"]:r for r in full}
    def event(row):
        net = row["net"]
        return row["sent"],net["drive"],[(t-net["start"],s) for t,s in net["spikes"]]
    require(all(event(r)==event(by_cue[r["cue"]]) for r in subset),"changed final blind test")


def branch(task):
    lab,name,arm,rec,texts,dest = task
    root = lab/"14/scale"/name/span_score.label(*audit.GUEST)
    path = root/"results.json"
    stats = json.loads(path.read_text())
    require(stats["initial"]==rec.base and stats["screens"]==texts and stats["binary"]==journal.fingerprint(rec.binary)
            and stats["journal"]==rec.journal,"different guest history")
    data = stats["branches"][arm]
    original = marker_compare.load(root/(arm+".json.gz"),data["trace"])
    history = original["history"]
    audit.examples(arm,history)
    view = exercises(rec.seed)
    run = partial(process,field=audit.GUEST)
    check = audit.Numerical(rec.table,rec.binary,rec.files,texts,width=audit.GUEST[0],wiring=audit.GUEST[1])
    state = field_audit.Plasticity()
    initial = marker_compare.load(root/"base.json.gz",stats["calibration"])
    require(span_score.digest(initial)==rec.free,"different calibration")
    carry = []
    for item in initial:
        carry = check.packet(item,state,"free",state.end+1,carry,item["sent"])
    baseline = marker_compare.load(root/"B.json.gz",stats["trace"])
    require(span_score.digest(baseline)==rec.blind,"different baseline")
    replies = [score([r for r in baseline if r["cue"] in view],view)]
    source = root/"base.nvm"
    parent = stats["initial"]
    lag = audit.LAGS[arm]
    summaries = []
    dest.mkdir(parents=True)
    with TemporaryDirectory() as temp:
        for i,item in enumerate(history,1):
            require(journal.fingerprint(source)==parent,"changed learning parent")
            target = Path(temp)/f"{i}.nvm"
            cue = item["cue"]
            with run(rec.binary,source,"lesson",target,lag=lag) as (decide,observe,_):
                sent,net = Replay.step(rec,decide,observe,[texts[s] for s in ("","",cue,cue+(item["example"] or ""))])
                require(item["sent"]==sent and item["net"]==net,"different recorded learning window")
                carry = check.packet(item,state,"lesson",state.end+1,carry,sent,gap=lag or 300)
            require(not carry and journal.fingerprint(source)==parent,"changed parent or residual")
            parent = journal.fingerprint(target)
            blind = fork(rec,texts,check,run,state,target,view)
            require(journal.fingerprint(target)==parent,"changed state during testing")
            trace = dest/f"{i:02}.json.gz"
            journal.store(trace,blind)
            replies.append(score(blind,view))
            summaries.append(dict(step=i,state=parent,trace=journal.fingerprint(trace)))
            source = target
    require(parent==data["state"]==journal.fingerprint(root/f"{arm}.nvm"),"different learning endpoint")
    matches(original["blind"],blind)
    return dict(seed=rec.seed,arm=arm,source=journal.fingerprint(path),totals=check.totals,
                probes=summaries,replies=replies,**path_metrics(replies,history))


def run(lab,dest,jobs):
    require(1<=jobs<=4 and not dest.exists(),"invalid job count or existing output")
    tasks = []
    with TemporaryDirectory() as temp:
        for name in mixed_score.NAMES:
            rec,texts = span_score.inputs(lab,name,Path(temp)/name)
            for arm in ARMS:
                tasks.append((lab,name,arm,rec,texts,dest/name/arm))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = []
            for item in pool.map(branch,tasks):
                print(item["seed"],item["arm"],[s["total"] for s in item["steps"]],flush=True)
                cases.append(item)
    for seed in (7811,7813):
        data = {c["arm"]:c for c in cases if c["seed"]==seed}
        require(data["H"]["probes"][:12]==data["N"]["probes"][:12],"different unassisted histories")
    totals = sum((Counter(c["totals"]) for c in cases),Counter())
    journal.store(dest/"results.json",dict(post_hoc=True,cases=cases,totals=totals))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=2)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
