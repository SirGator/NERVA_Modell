"""E9e. Run each tutor from a verified E9b x0, with actual action-dependent RGB outcomes."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import delay, delay_score, field_score, mixed, mixed_score, repeat
from .audit import require
from .lesson import process

GUEST = (16384,91)
TRAINED = ("x "," x","xx")


def inputs(lab,name,work):
    rec,texts,initial,view,meta = delay_score.inputs(lab,name,work)
    known = journal.fingerprint(lab/"09/echo-field")
    branches = {}
    for pair in field_score.CONDITIONS:
        path = lab/"09/scale"/name/field_score.label(*pair)
        reference = json.loads((path/"results.json").read_text())
        source = path/"x0.nvm"
        sha = journal.fingerprint(source)
        require(reference["binary"]==known and reference["seed"]==rec.seed
                and (reference["hidden"],reference["wiring"])==pair and sha==reference["checkpoints"]["x0"],
                "unmatched E9b state")
        if pair==GUEST:
            require(sha==meta["checkpoints"]["x0"]==journal.fingerprint(initial),"different guest control")
        branches[pair] = (source,sha,reference["branches"]["x0"]["tests"]["0"])
    return rec,texts,view,branches


def teach(rec,texts,source,target,run,arm):
    visible = {v:k for k,v in rec.templates.items()}
    history = []
    with run(rec.binary,source,"lesson",target,lead=delay.LIVE) as (decide,observe,_):
        def perform(j,cue,example=None,feedback=None):
            symbol = feedback["text"] if feedback else ""
            screens = [texts[s] for s in ("",symbol,cue,cue+(example or ""))]
            sent,net = rec.step(decide,observe,screens)
            history.append(dict(j=j,cue=cue,example=example,feedback=feedback,
                                expected=mixed.expected(cue),sent=sent,net=net))
            return visible[rec.templates[sent]]
        repeat.practice(arm,repeat.BUDGET,perform)
    return history


def measure(context,pair,arm,dest):
    rec,texts,view,branches = context
    source,initial,base = branches[pair]
    run = partial(process,field=pair)
    state = dest/(arm+".nvm")
    history = teach(rec,texts,source,state,run,arm)
    require(initial==journal.fingerprint(source),"changed E9b parent")
    digest = journal.fingerprint(state)
    tests,records = {},[]
    last = 0
    for end in (0,*mixed_score.INTERVALS):
        entry = dict(step=end)
        if end:
            target = dest/f"{arm}-{end}.nvm"
            entry["free"] = mixed_score.free(rec,state,target,end-last,run=run)
            entry["sha256"] = journal.fingerprint(target)
            state = target
        tests[str(end)],entry["blind"] = mixed_score.probe(rec,state,view,run=run)
        records.append(entry)
        last = end
    raw = dest/(arm+".json.gz")
    journal.store(raw,dict(history=history,retention=records))
    return dict(tests=tests,state=digest,trace=journal.fingerprint(raw),initial=initial,
                baseline=base,examples=sum(r["example"] is not None for r in history))


def run(lab,dest,jobs):
    require(1<=jobs<=16,"invalid parallelism")
    dest.mkdir(parents=True)
    binary = journal.fingerprint(lab/"09/echo-delay")
    with TemporaryDirectory() as temp:
        data = {n:inputs(lab,n,Path(temp)/n) for n in mixed_score.NAMES}
        cases = [(n,p) for p in (GUEST,*(p for p in reversed(field_score.CONDITIONS) if p!=GUEST))
                 for n in mixed_score.NAMES]
        reports = {}
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            tasks = {}
            for name,pair in cases:
                folder = dest/name/field_score.label(*pair)
                folder.mkdir(parents=True)
                for arm in repeat.ARMS:
                    future = pool.submit(measure,data[name],pair,arm,folder)
                    tasks[future] = name,pair,arm,folder
            for future in as_completed(tasks):
                name,pair,arm,folder = tasks[future]
                report = reports.setdefault((name,pair),{})
                report[arm] = future.result()
                if len(report)==len(repeat.ARMS):
                    ordered = {a:report[a] for a in repeat.ARMS}
                    result = dict(seed=data[name][0].seed,hidden=pair[0],wiring=pair[1],binary=binary,
                                  lead=delay.LIVE,branches=ordered)
                    journal.store(folder/"results.json",result)
                    print(name,pair,[(v["examples"],v["tests"]["0"]["new"]) for v in ordered.values()],
                          flush=True)
    require(binary==journal.fingerprint(lab/"09/echo-delay"),"build changed")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
