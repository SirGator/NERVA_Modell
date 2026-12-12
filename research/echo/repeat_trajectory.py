"""E9e. Restore each plastic group, probe a frozen copy, then resume only the plastic state."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from itertools import groupby
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

from observatory import journal
from . import delay_audit, delay_score, mixed_score, repeat_audit
from .audit import require
from .lesson import process
from .marker_compare import load
from .transfer_audit import WINDOW, archive

GUEST = (16384,91)
TRAINED = ("x "," x","xx")
RUN = partial(process,field=GUEST)


def groups(arm,history):
    """The observable replies determine the next role, never any of the probe responses."""
    plan = repeat_audit.roles(arm,history)
    for row,part in zip(history,plan,strict=True):
        require(all(row[k]==part[k] for k in ("j","cue","feedback","example","expected")),
                "different tutor history")
    return [list(items) for _,items in groupby(plan,key=lambda r:r["group"])]


def probe(rec,check,path,view,state):
    sha = journal.fingerprint(path)
    graph = check.inspect(path,sha,state)
    score,blind = mixed_score.probe(rec,path,view,run=RUN)
    for j,item in enumerate(blind):
        check.packet(item,state,"blind",state.end+1+j*WINDOW,[],cue=item["cue"])
    require(journal.fingerprint(path)==sha,"frozen test altered plastic checkpoint")
    replies = score["replies"]
    complete = all(replies[c]==("d" if c=="xx" else "a") for c in TRAINED)
    return dict(graph=graph,test=score,corrected=complete),blind


def branch(context,arm,work):
    rec,texts,source,view,history,folder,report = context
    info = report["branches"][arm]
    trace = load(folder/(arm+".json.gz"),info["trace"])
    lesson = trace["history"]
    plan = groups(arm,lesson)
    check = repeat_audit.Numerical(rec.table,rec.binary,rec.files,texts,*GUEST)
    state = repeat_audit.previous.copy_state(history)
    before,raw = probe(rec,check,source,view,state)
    require(before["graph"]["sha256"]==info["initial"] and before["test"]==info["baseline"],
            "different initial state or baseline")
    series,records = [],[dict(end=0,blind=raw)]
    for parts in plan:
        first,last = parts[0],parts[-1]
        target = work/f"{arm}-{first['group']}.nvm"
        with RUN(rec.binary,source,"lesson",target,lead=check.lead) as (decide,observe,_):
            for item in parts:
                cue,example = item["cue"],item["example"] or ""
                symbol = item["feedback"]["text"] if item["feedback"] else ""
                sent,net = rec.step(decide,observe,[texts[s] for s in ("",symbol,cue,cue+example)])
                logged = lesson[item["j"]]
                require(sent==logged["sent"] and net==logged["net"],"split teaching differs from recording")
                check.packet(logged,state,"lesson",state.end+1,[],cue=cue,text=symbol,example=example)
        require(journal.fingerprint(source)==(series[-1] if series else before)["graph"]["sha256"],
                "source modified during resume")
        if series:
            source.unlink()
        source = target
        current,blind = probe(rec,check,source,view,state)
        end = last["j"]+1
        series.append(dict(group=first["group"],end=end,cue=first["cue"],stage=first["stage"],
                           examples=last["count"],first=lesson[first["j"]]["sent"],
                           retried=last["role"]=="retry",
                           retry=lesson[last["j"]]["sent"] if last["role"]=="retry" else None,**current))
        records.append(dict(end=end,blind=blind))
    require(series[-1]["end"]==48 and series[-1]["graph"]["sha256"]==info["state"]
            ==journal.fingerprint(folder/(arm+".nvm")) and series[-1]["test"]==info["tests"]["0"]
            and records[-1]["blind"]==trace["retention"][0]["blind"],"mismatched final state or blind test")
    path = work/(arm+".json.gz")
    journal.store(path,records)
    return dict(initial=before,groups=series,trace=journal.fingerprint(path),totals=check.totals)


def context(lab,name,work):
    rec,texts,source,view,meta = delay_score.inputs(lab,name,work)
    root = lab/"09"
    folder = root/"repeat/scale"/name/"n16384-s91"
    report = json.loads((folder/"results.json").read_text())
    require((report["hidden"],report["wiring"])==GUEST and report["lead"]==delay_audit.LIVE
            and report["binary"]==journal.fingerprint(rec.binary) and report["seed"]==rec.seed
            and meta["checkpoints"]["x0"]==journal.fingerprint(source),"wrong scale condition")
    field,early = archive(root/"field"/name,journal.fingerprint(root/"echo-field"))
    require(meta["parent_journal"]==field["hashes"]["journal.jsonl"],"different E9b archive")
    state = repeat_audit.field.Plasticity()
    for r in early[:68]:
        state.advance(r["net"])
    return rec,texts,source,view,state,folder,report


def confirm(folder,context,branches):
    rec,texts,initial,_,_,source,report = context
    meta,rows = archive(folder,report["binary"])
    require(repeat_audit.schedule(meta,rows)==rec.table and rec.seed==meta["seed"] and
            meta["checkpoints"]["x0"]==journal.fingerprint(initial)==journal.fingerprint(folder/"x0.nvm"),
            "wrong physical recording")
    totals = Counter()
    for arm,stats in branches.items():
        info = report["branches"][arm]
        trace = load(source/(arm+".json.gz"),info["trace"])
        require(meta["checkpoints"][arm]==info["state"]==journal.fingerprint(folder/(arm+".nvm")),
                "different physical checkpoint")
        recorded = [r for r in rows if r["arm"]==arm]
        for r,actual in zip([*trace["history"],*trace["retention"][0]["blind"]],recorded,strict=True):
            require(all(actual[k]==v for k,v in r.items()),"different physical response")
            cue = r["cue"]
            mark = r["feedback"]["text"] if r.get("feedback") else ""
            require([actual[k] for k in ("before","after","stimulus","demonstration","answer")]==
                    [texts[s] for s in ("",mark,cue,cue+(r.get("example") or ""),r["sent"] or "")],
                    "different physical frames")
        totals.update(stats["totals"])
        totals.update(groups=len(stats["groups"]),matched=len(recorded))
    return dict(seed=rec.seed,binary=report["binary"],initial=meta["checkpoints"]["x0"],
                journal=meta["hashes"]["journal.jsonl"],source=journal.fingerprint(source/"results.json"),
                branches=branches,totals=totals)


def run(lab,dest,jobs):
    require(1<=jobs<=6 and not dest.exists(),"invalid job limit or existing output")
    with TemporaryDirectory() as temp:
        work = Path(temp)
        contexts,results = {},{}
        for name in mixed_score.NAMES:
            path = work/name
            path.mkdir()
            contexts[name] = context(lab,name,path/"frames")
            results[name] = {}
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = {pool.submit(branch,contexts[n],a,work/n):(n,a)
                       for a in repeat_audit.ARMS for n in mixed_score.NAMES}
            for job in as_completed(futures):
                n,a = futures[job]
                results[n][a] = job.result()
                print(n,a,results[n][a]["totals"],flush=True)
        for name in mixed_score.NAMES:
            live = lab/"09/repeat"/name
            for _ in range(600):
                if json.loads((live/"meta.json").read_text()).get("completed"):
                    break
                time.sleep(1)
            branches = {a:results[name][a] for a in repeat_audit.ARMS}
            result = confirm(live,contexts[name],branches)
            target = dest/name
            target.mkdir(parents=True)
            for a in branches:
                path = target/(a+".json.gz")
                path.write_bytes((work/name/path.name).read_bytes())
                require(journal.fingerprint(path)==branches[a]["trace"],"changed group series")
            journal.store(target/"results.json",result)
            print(name,result["totals"],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
