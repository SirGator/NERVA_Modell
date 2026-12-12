"""E9e. Fix each learner's P exercise schedule and replace only visible feedback letters."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from observatory import journal
from . import field_score, marker_compare, mixed_score, repeat_audit, repeat_compare, repeat_score
from .audit import require
from .lesson import process
from .lesson_score import Replay
from .transfer_audit import WINDOW

VARIANTS = ("original","blank","pq","qp")


def schedule(plan,variant):
    """No decisions from the new branch enter this schedule."""
    require(variant in VARIANTS,"unregistered control")
    ordinal = 0
    for role in plan:
        mark = ""
        if role["feedback"]:
            if variant=="original":
                mark = role["feedback"]["text"]
            elif variant!="blank":
                mark = variant[ordinal%2]
            ordinal += 1
        yield role["cue"],role["example"] or "",mark


def verify_pair(schedules):
    require(set(schedules)==set(VARIANTS),"missing control")
    n = 0
    for original,blank,pq,qp in zip(*(schedules[k] for k in VARIANTS),strict=True):
        require(original[:2]==blank[:2]==pq[:2]==qp[:2] and not blank[2],"different example or cue")
        if original[2]:
            require((pq[2],qp[2])==(("p","q") if n%2==0 else ("q","p")),"incorrect marker balance")
            n += 1
        else:
            require(not pq[2] and not qp[2],"extra marker")
    return n


def evaluate(task):
    lab,name,pair,rec,texts,view,dest = task
    root = lab/"09"
    tag = field_score.label(*pair)
    folder = root/"repeat/scale"/name/tag
    source = root/"scale"/name/tag/"x0.nvm"
    matched = json.loads((folder/"results.json").read_text())
    require(matched["binary"]==journal.fingerprint(rec.binary) and matched["seed"]==rec.seed
            and (matched["hidden"],matched["wiring"])==pair,"incorrect reference")
    stats = matched["branches"]["P"]
    original = marker_compare.load(folder/"P.json.gz",stats["trace"])
    history = original["history"]
    plan = repeat_audit.roles("P",history)
    repeat_compare.practice(plan,history)
    series = {v:list(schedule(plan,v)) for v in VARIANTS}
    marks = verify_pair(series)
    check = repeat_audit.Numerical(rec.table,rec.binary,rec.files,texts,*pair)
    start,sha,base = repeat_compare.initial(root,name,pair,check,[r["cue"] for r in view])
    require(stats["initial"]==sha and stats["baseline"]==base,"incorrect prehistory")
    run = partial(process,field=pair)
    results = {}
    dest.mkdir(parents=True)
    for variant,lessons in series.items():
        state = marker_compare.copy_state(start)
        target = dest/(variant+".nvm")
        rows = []
        with run(rec.binary,source,"lesson",target,lead=1200) as (decide,observe,_):
            for cue,example,text in lessons:
                keys = [texts[s] for s in ("",text,cue,cue+example)]
                sent,net = Replay.step(rec,decide,observe,keys)
                r = dict(sent=sent,net=net,cue=cue,example=example,text=text)
                check.packet(r,state,"lesson",state.end+1,[],cue=cue,text=text,example=example)
                rows.append(r)
        digest = journal.fingerprint(target)
        check.inspect(target,digest,state)
        # Reuse only full recorded probe images and the chosen key's own effect.
        with run(rec.binary,target,"blind") as (decide,observe,_):
            blind = []
            for j,item in enumerate(view):
                keys = [item[k] for k in mixed_score.FIELDS]
                require(item["feedback"] is None and item["example"] is None and keys[0]==keys[1]==texts[""]
                        and keys[2]==keys[3]==texts[item["cue"]],"non-blind stimulus")
                sent,net = Replay.step(rec,decide,observe,keys)
                r = dict(cue=item["cue"],sent=sent,net=net)
                check.packet(r,state,"blind",state.end+1+j*WINDOW,[],cue=item["cue"])
                blind.append(r)
        require(sha==journal.fingerprint(source) and digest==journal.fingerprint(target),"changed checkpoint")
        test = mixed_score.scores({r["cue"]:r["sent"] for r in blind})
        if variant=="original":
            require(digest==stats["state"] and all(r["sent"]==s["sent"] and r["net"]==s["net"]
                    for r,s in zip(rows,history,strict=True)) and blind==original["retention"][0]["blind"]
                    and test==stats["tests"]["0"],"original P failed to replicate")
        path = dest/(variant+".json.gz")
        journal.store(path,dict(lesson=rows,blind=blind))
        results[variant] = dict(test=test,trained=len(repeat_compare.correct(test)),state=digest,
                trace=journal.fingerprint(path),substitutions=sum(s!=t for s,t in zip(lessons,series["original"],strict=True)),
                choices=sum(r["sent"]!=s["sent"] for r,s in zip(rows,history,strict=True)),
                identical=test["replies"]==stats["tests"]["0"]["replies"])
    result = dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],marks=marks,
                  initial=sha,source=stats["trace"],variants=results,totals=check.totals)
    journal.store(dest/"results.json",result)
    return result


def compare(lab,dest,jobs):
    require(1<=jobs<=8,"invalid parallelism")
    dest.mkdir(parents=True)
    tasks = []
    with TemporaryDirectory() as work:
        for name in mixed_score.NAMES:
            rec,texts,view,_ = repeat_score.inputs(lab,name,Path(work)/name)
            args = SimpleNamespace(**{k:getattr(rec,k) for k in ("seed","binary","table","templates","files")})
            for pair in reversed(field_score.CONDITIONS):
                tasks.append((lab,name,pair,args,texts,view,dest/name/field_score.label(*pair)))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(evaluate,tasks))
    report = {}
    for variant in VARIANTS:
        values = [c["variants"][variant] for c in cases]
        report[variant] = dict(complete=sum(v["trained"]==3 for v in values),
                        trained=sum(v["trained"] for v in values),new=sum(v["test"]["new"] for v in values),
                        same=sum(v["identical"] for v in values),changed_keys=sum(v["choices"] for v in values),
                        substituted=sum(v["substitutions"] for v in values))
    return dict(marks=sum(c["marks"] for c in cases),summary=report,
                totals=sum((c["totals"] for c in cases),Counter()),cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    result = compare(args.lab.resolve(),args.dest.resolve(),args.jobs)
    journal.store(args.dest/"comparison.json",result)
    print(result["summary"],result["totals"])
