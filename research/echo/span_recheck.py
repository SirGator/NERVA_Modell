"""E14a. Repeat the two early D tests on the remaining 22 configurations, with no tuning."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

from observatory import journal
from . import contrast_compare, field_audit, marker_compare, mixed_score
from . import span_audit as audit, span_compare as analysis, span_score
from .audit import require
from .lesson import process
from .lesson_score import Replay
from .spacing_score import relative_arrivals


def pairs():
    return [(n,w) for n in reversed(analysis.WIDTHS) for w in (101,102,103) if (n,w)!=audit.GUEST]


def run_case(task):
    root,rec,texts,pair,dest,deadline = task
    report = root/"results.json"
    while not report.is_file():
        require(time.monotonic()<deadline,"missing D run")
        time.sleep(3)
    stats = json.loads(report.read_text())
    require(stats["binary"]==journal.fingerprint(rec.binary) and stats["screens"]==texts
            and (stats["seed"],stats["hidden"],stats["wiring"])==(rec.seed,*pair)
            and pair in pairs() and stats["journal"]==rec.journal,"different configuration")
    demo = marker_compare.load(root/"D.json.gz",stats["branches"]["D"]["trace"])["history"]
    audit.examples("D",demo)
    run = partial(process,field=pair)
    view = audit.probes(rec.seed)
    dest.mkdir(parents=True)
    check = audit.Numerical(rec.table,rec.binary,rec.files,texts,width=pair[0],wiring=pair[1])
    state = field_audit.Plasticity()
    initial = marker_compare.load(root/"base.json.gz",stats["calibration"])
    require(len(initial)==32 and relative_arrivals(initial)==rec.noise,"different initial background")
    carry = analysis.advance(check,state,[],initial,"free")
    source = root/"base.nvm"
    parent = stats["initial"]
    check.inspect(source,parent,state)
    results,probes = {"B":stats["baseline"]},{}
    for step,items in ((5,demo[:5]),(6,demo[5:6])):
        target = dest/f"D{step}.nvm"
        with run(rec.binary,source,"lesson",target,lag=300) as (decide,observe,_):
            for item in items:
                cue = item["cue"]
                keys = [texts[s] for s in ("","",cue,cue+item["example"])]
                sent,net = Replay.step(rec,decide,observe,keys)
                require(item["sent"]==sent and item["net"]==net,"different trajectory at early split")
                carry = check.packet(item,state,"lesson",state.end+1,carry,sent)
        require(journal.fingerprint(source)==parent,"changed learning parent")
        parent = journal.fingerprint(target)
        graph = check.inspect(target,parent,state)
        test,blind = span_score.probe(rec,texts,target,run,32+step)
        contrast_compare.evaluate(check,state,carry,blind,view,test,analysis.GROUPS)
        require(journal.fingerprint(target)==parent,"changed learning state after blind trial")
        path = dest/f"D{step}.json.gz"
        journal.store(path,blind)
        probes[str(step)] = dict(trace=journal.fingerprint(path),graph=graph)
        results[str(step)] = test
        source = target
    case = dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],source=journal.fingerprint(report),
                totals=check.totals,tests=results,probes=probes)
    journal.store(dest/"results.json",case)
    print(rec.seed,pair,[analysis.count(t)["points"] for t in results.values()],flush=True)
    return case


def summary(cases):
    tests = {k:contrast_compare.total(analysis.count(c["tests"][k]) for c in cases) for k in ("B","5","6")}
    pairs = {a+"_to_"+b:contrast_compare.total(analysis.changes(c["tests"][a],c["tests"][b])
             for c in cases) for a,b in (("B","5"),("5","6"))}
    return dict(count=len(cases),tests=tests,pairs=pairs)


def run(lab,dest,jobs,timeout):
    require(1<=jobs<=4 and not dest.exists(),"invalid job count or existing output")
    tasks = []
    deadline = time.monotonic()+timeout
    with TemporaryDirectory() as temp:
        data = {n:span_score.inputs(lab,n,Path(temp)/n) for n in mixed_score.NAMES}
        for pair in pairs():
            for name in mixed_score.NAMES:
                key = Path(name)/span_score.label(*pair)
                tasks.append((lab/"14/scale"/key,*data[name],pair,dest/key,deadline))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(run_case,tasks))
    require(len(cases)==22,"incomplete early confirmation")
    journal.store(dest/"results.json",dict(post_hoc=True,cases=cases,overall=summary(cases),
                  by_size={n:summary([c for c in cases if c["hidden"]==n]) for n in analysis.WIDTHS},
                  totals=contrast_compare.total(c["totals"] for c in cases)))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=3)
    parser.add_argument("--wait",type=int,default=0)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs,args.wait)
