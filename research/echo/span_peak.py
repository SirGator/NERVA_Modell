"""E14a. Post hoc full blind probes at steps five and six with the same free continuation."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast_compare, contrast_score, field_audit, marker_compare, mixed_score
from . import span_audit as audit, span_compare as analysis, span_score
from .audit import require
from .lesson import process
from .lesson_score import Replay
from .spacing_score import relative_arrivals
from .transfer_audit import archive

ARMS = ("D","H")
STEPS = (5,6)


def exercises(rows,arm,n):
    require(arm in ARMS and type(n) is int and n in STEPS,"unregistered early condition")
    history = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
    audit.examples(arm,history)
    return history[:n]


def execute(task):
    lab,name,arm,n,rec,texts,dest = task
    folder = lab/"14"/name
    meta,rows = archive(folder,journal.fingerprint(rec.binary))
    require(audit.schedule(meta,rows)==rec.table and rec.base==meta["checkpoints"]["base"]
            and texts==audit.stable(folder,meta,rows,audit.ancestry(lab,name,meta)),"wrong recording")
    dest.mkdir(parents=True)
    check = audit.Numerical(rec.table,rec.binary,rec.files,texts,width=audit.GUEST[0],wiring=audit.GUEST[1])
    state = field_audit.Plasticity()
    carry = analysis.advance(check,state,[],[{k:r[k] for k in ("sent","noise","net")} for r in rows[:32]],"free")
    run = partial(process,field=audit.GUEST)
    parent = folder/"base.nvm"
    source = dest/"early.nvm"
    require(journal.fingerprint(parent)==rec.base,"changed free parent")
    history = exercises(rows,arm,n)
    with run(rec.binary,parent,"lesson",source,lag=audit.LAGS[arm]) as (decide,observe,_):
        for r in history:
            keys = [r[k] for k in ("before","after","stimulus","demonstration")]
            sent,net = Replay.step(rec,decide,observe,keys)
            require(sent==r["sent"] and net==r["net"],"different guest trajectory")
            carry = check.packet(r,state,"lesson",state.end+1,carry,sent)
    initial = journal.fingerprint(source)
    early = check.inspect(source,initial,state)
    view = audit.probes(rec.seed)
    immediate,blind = span_score.probe(rec,texts,source,run,32+n)
    contrast_compare.evaluate(check,state,carry,blind,view,immediate,analysis.GROUPS)
    target = dest/"late.nvm"
    actions = contrast_score.free(rec,source,target,run,60,32+n)
    carry = analysis.advance(check,state,carry,actions,"free")
    sha = journal.fingerprint(target)
    late = check.inspect(target,sha,state)
    later,delayed = span_score.probe(rec,texts,target,run,92+n)
    contrast_compare.evaluate(check,state,carry,delayed,view,later,analysis.GROUPS)
    require(journal.fingerprint(parent)==rec.base and journal.fingerprint(source)==initial
            and journal.fingerprint(target)==sha,"changed test parent")
    path = dest/"trace.json.gz"
    journal.store(path,dict(blind=blind,free=actions,delayed=delayed))
    return dict(seed=rec.seed,arm=arm,n=n,journal=meta["hashes"]["journal.jsonl"],
                indices=[r["i"] for r in history],early=early,late=late,totals=check.totals,
                tests={"0":immediate,"60":later},trace=journal.fingerprint(path)),relative_arrivals(actions)


def summarize(cases):
    require(len(cases)==8 and {(c["seed"],c["arm"],c["n"]) for c in cases}==
            {(seed,a,n) for seed in (7811,7813) for a in ARMS for n in STEPS},"wrong early comparison")
    groups,paired = {},{}
    for t in analysis.TIMES:
        groups[t],paired[t] = {},{}
        by_seed = {}
        for case in cases:
            key = case["arm"]+str(case["n"])
            by_seed.setdefault(case["seed"],{})[key] = case["tests"][t]
        for key in ("D5","H5","D6","H6"):
            groups[t][key] = contrast_compare.total(analysis.count(v[key]) for v in by_seed.values())
        for a,b in (("D5","D6"),("H5","H6"),("H5","D5"),("H6","D6")):
            paired[t][a+"_to_"+b] = contrast_compare.total(analysis.changes(v[a],v[b]) for v in by_seed.values())
    return dict(post_hoc=True,cases=cases,groups=groups,paired=paired,
                totals=contrast_compare.total(c["totals"] for c in cases))


def run(lab,dest,jobs):
    require(1<=jobs<=4 and not dest.exists(),"invalid job count or existing output")
    tasks = []
    with TemporaryDirectory() as temp:
        for name in mixed_score.NAMES:
            rec,texts = span_score.inputs(lab,name,Path(temp)/name)
            for arm in ARMS:
                for n in STEPS:
                    tasks.append((lab,name,arm,n,rec,texts,dest/name/(arm+str(n))))
        noise,cases = {},[]
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            for case,arrivals in pool.map(execute,tasks):
                require(noise.setdefault(case["seed"],arrivals)==arrivals,"different free background")
                cases.append(case)
                print(case["seed"],case["arm"],case["n"],
                      [analysis.count(v)["points"] for v in case["tests"].values()],flush=True)
    journal.store(dest/"results.json",summarize(cases))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=2)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
