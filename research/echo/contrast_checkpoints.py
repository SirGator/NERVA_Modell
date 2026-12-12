"""E11 post hoc. Test the original binary on first-block prefixes, independently of timing estimates."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast_audit as audit, contrast_compare, contrast_score, contrast_timing
from . import marker_compare, mixed_score, revision_onset, stop_birth, stop_witness
from .audit import require
from .lesson import process
from .lesson_score import Replay

STEPS = (1,7,10)


def run_one(task):
    lab,name,pair,rec,texts,parent,folder,estimates = task
    p = lab/"11/scale"/name/stop_birth.label(*pair)
    result = p/"results.json"
    stats = json.loads(result.read_text())
    require(stats["initial"]==parent[1] and estimates["source"]==journal.fingerprint(result)
            and stats["screens"]==texts and stats["binary"]==journal.fingerprint(rec.binary),
            "different experiment or parent")
    recorded = marker_compare.load(p/"A.json.gz",stats["branches"]["A"]["trace"])["history"]
    baseline = marker_compare.load(p/"B.json.gz",stats["trace"])
    require(audit.examples("A",recorded)==stats["branches"]["A"]["mask"],"wrong examples")
    patterns = {row["cue"]:stop_witness.impulses(row,300) for row in baseline}
    state,carry,sha,old,_ = audit.history(lab,name,pair)
    require((sha,old)==parent[1:] and list(patterns)==audit.probes(rec.seed),"wrong ancestry or order")
    run = partial(process,field=pair)
    observations = []
    folder.mkdir(parents=True)
    for step in STEPS:
        path = folder/f"A-{step}.nvm"
        # Always begin at V64. No test or shorter prefix is an ancestor.
        with run(rec.binary,parent[0],"lesson",path) as (decide,observe,_):
            for r in recorded[:step]:
                cue = r["cue"]
                keys = [texts[s] for s in ("","",cue,cue+(r["example"] or ""))]
                sent,net = Replay.step(rec,decide,observe,keys)
                require(sent==r["sent"] and net==r["net"],"prefix decision differs from full branch")
        digest = journal.fingerprint(path)
        scores,rows = contrast_score.probe(rec,texts,path,run,200+step)
        require(digest==journal.fingerprint(path),"blind test changed prefix")
        while state.end<(200+step)*50_000:
            row = recorded[state.end//50_000-200]
            carry = revision_onset.advance(state,row,rec.table,"lesson",carry)
        predicted = contrast_timing.predict(state,patterns,rec.table,carry)
        contrast_timing.verify(rows,patterns,predicted,scores,state.end+1)
        require(contrast_compare.counts(scores)==estimates["arms"]["A"]["series"][step],
                "different step score")
        trace = folder/f"blind-{step}.json.gz"
        journal.store(trace,rows)
        observations.append(dict(step=step,state=digest,trace=journal.fingerprint(trace),tests=scores))
    require(journal.fingerprint(parent[0])==parent[1],"changed V64")
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],source=estimates["source"],observations=observations)


def run(lab,dest,jobs):
    require(1<=jobs<=8 and not dest.exists(),"invalid job count or existing output")
    anchor = lab/"11/timing.json"
    timing = json.loads(anchor.read_text())
    tasks = []
    with TemporaryDirectory() as work:
        for name in mixed_score.NAMES:
            rec,texts,parents = contrast_score.inputs(lab,name,Path(work)/name)
            for pair in reversed(stop_birth.PAIRS):
                case, = [c for c in timing["cases"] if (c["seed"],c["hidden"],c["wiring"])==(rec.seed,*pair)]
                folder = dest/name/stop_birth.label(*pair)
                tasks.append((lab,name,pair,rec,texts,parents[pair],folder,case))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(run_one,tasks))
    verified = len(cases)*len(STEPS)*72*2
    report = dict(post_hoc=True,timing=journal.fingerprint(anchor),verified_motor_values=verified,cases=cases)
    journal.store(dest/"results.json",report)
    print("verified",verified)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
