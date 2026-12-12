"""E12 post hoc. Compare all eight possible first exercises with one free window from V64."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast_audit as audit, contrast_compare as scores, contrast_score
from . import marker_compare, mixed_score, stop_birth, weave_audit, weave_compare, weave_score
from .audit import require
from .lesson import process
from .lesson_score import Replay

STARTS = (None,*weave_audit.TRAIN)


def match(row,cue,anchors):
    """Match the actual free trajectory and both first exercises where available."""
    if cue is None:
        require(set(row)=={"sent","net","noise"},"unexpected free inputs")
    else:
        require(set(row)=={"sent","net","cue","example"} and row["cue"]==cue
                and cue in weave_audit.TRAIN and row["example"] is None,"wrong first exercise")
    if cue in anchors:
        require(row==anchors[cue],"different first step from the complete experiment")


def run_one(task):
    lab,name,pair,rec,texts,parent,folder,case = task
    p = lab/"12/scale"/name/stop_birth.label(*pair)
    result = p/"results.json"
    stats = json.loads(result.read_text())
    source,initial,previous = parent
    require(case["source"]==journal.fingerprint(result) and stats["initial"]==initial
            and stats["source"]==previous and stats["binary"]==journal.fingerprint(rec.binary)
            and stats["screens"]==texts and stats["baseline"]==case["baseline"],"different E12 source")
    anchors = {}
    for cue,arm in zip((None,STARTS[1],STARTS[-1]),"FIJ",strict=True):
        trace = marker_compare.load(p/f"{arm}.json.gz",stats["branches"][arm]["trace"])
        anchors[cue] = trace["history"][0]
    model,residual,sha,old,_ = audit.history(lab,name,pair)
    require((sha,old)==(initial,previous),"wrong V64 history")
    check = audit.Numerical(rec.table,rec.binary,rec.files,texts,width=pair[0],wiring=pair[1])
    check.inspect(source,initial,model)
    run = partial(process,field=pair)
    observations = []
    folder.mkdir(parents=True)
    view = weave_audit.probes(rec.seed)
    for i,cue in enumerate(STARTS):
        target = folder/f"{i}.nvm"
        if cue is None:
            row, = contrast_score.free(rec,source,target,run,1,200)
        else:
            with run(rec.binary,source,"lesson",target) as (decide,observe,_):
                sent,net = Replay.step(rec,decide,observe,[texts[s] for s in ("","",cue,cue)])
                row = dict(cue=cue,sent=sent,net=net,example=None)
        match(row,cue,anchors)
        state = marker_compare.copy_state(model)
        phase = "free" if cue is None else "lesson"
        carry = check.packet(row,state,phase,state.end+1,residual,row["sent"])
        digest = journal.fingerprint(target)
        if i==1:
            before = lab/"11/checkpoints"/name/p.name/"A-1.nvm"
            require(digest==journal.fingerprint(before),"different state after first g in E11")
        stats_one,rows = weave_score.probe(rec,texts,target,run,201)
        check.inspect(target,digest,state)
        tests = scores.evaluate(check,state,carry,rows,view,stats_one,weave_compare.GROUPS)
        trace = folder/f"{i}.json.gz"
        journal.store(trace,dict(first=row,blind=rows))
        observations.append(dict(cue=cue,sent=row["sent"],state=digest,
                                 trace=journal.fingerprint(trace),tests=tests))
    require(journal.fingerprint(source)==initial,"changed V64")
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],source=case["source"],initial=initial,
                totals=check.totals,baseline=case["baseline"],observations=observations)


def summary(cases):
    require(cases and all(tuple(r["cue"] for r in c["observations"])==STARTS for c in cases),
            "missing or reordered starting tasks")
    result = []
    for i,cue in enumerate(STARTS):
        items = [c["observations"][i] for c in cases]
        tests = scores.total(weave_compare.count(item["tests"]) for item in items)
        diffs = {}
        for ref in ("baseline","free"):
            before = [c["baseline"] if ref=="baseline" else c["observations"][0]["tests"] for c in cases]
            diffs[ref] = {}
            for group,displays in weave_compare.GROUPS.items():
                changed = [(v["replies"][s],r["tests"]["replies"][s])
                           for v,r in zip(before,items,strict=True) for s in displays
                           if v["replies"][s]!=r["tests"]["replies"][s]]
                diffs[ref][group] = len(changed)
        result.append(dict(cue=cue,a=sum(r["sent"]=="a" for r in items),
                           d=sum(r["sent"]=="d" for r in items),tests=tests,different=diffs))
    return result


def run(lab,dest,jobs):
    require(1<=jobs<=8 and not dest.exists(),"invalid job count or existing output")
    anchor = lab/"12/comparison.json"
    digest = journal.fingerprint(anchor)
    data = json.loads(anchor.read_text())
    tasks = []
    with TemporaryDirectory() as work:
        for name in mixed_score.NAMES:
            rec,texts,parents = weave_score.inputs(lab,name,Path(work)/name)
            for pair in reversed(stop_birth.PAIRS):
                case, = [c for c in data["cases"] if (c["seed"],c["hidden"],c["wiring"])==(rec.seed,*pair)]
                folder = dest/name/stop_birth.label(*pair)
                tasks.append((lab,name,pair,rec,texts,parents[pair],folder,case))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(run_one,tasks))
    require(digest==journal.fingerprint(anchor),"changed comparison")
    report = dict(post_hoc=True,comparison=digest,overall=summary(cases),
                  totals=scores.total(c["totals"] for c in cases),cases=cases)
    journal.store(dest/"results.json",report)
    print(report["totals"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
