"""E9f. Build independently verified sensory populations from the original E9b teaching frames."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import field_audit as field
from . import field_score, lesson_audit, mixed_score
from .audit import require
from .lesson import process
from .marker_compare import Numerical
from .spacing_score import relative_arrivals
from .transfer_audit import WINDOW

PAIRS = tuple((n,w) for n in (4096,16384,32768) for w in (101,102,103))
GUEST = (32768,101)
STAGES = (("base",32,None),("wrong",12,300),("x0",24,450))


def label(count,wiring):
    require(type(count) is int and type(wiring) is int and (count,wiring) in PAIRS,
            "unregistered E9f population")
    return f"n{count}-s{wiring}"


def folder(lab,name,pair):
    require(name in mixed_score.NAMES,"unknown guest")
    return lab/"09/stop/birth"/name/label(*pair)


def verified(lab,name,pair):
    """Check all three stored checkpoints and the training traces before returning x0."""
    path = folder(lab,name,pair)
    data = json.loads((path/"results.json").read_text())
    arms = {a for a,_,_ in STAGES}
    require((data["hidden"],data["wiring"])==pair and f'{data["seed"]}-{data["layout"]}'==name
            and data["binary"]==journal.fingerprint(lab/"09/echo-stop")
            and data["journal"]==journal.fingerprint(lab/"09"/name/"journal.jsonl")
            and data["calibration"]==journal.fingerprint(lab/"08/long"/name/"journal.jsonl")
            and set(data["checkpoints"])==set(data["branches"])==arms,"different birth history")
    end = 0
    for arm,count,lag in STAGES:
        end += count*WINDOW
        stats = data["branches"][arm]
        graph = stats["graph"]
        require(stats["lag"]==lag and len(stats["training"]["replies"])==count
                and graph["fixed"]==3*pair[0]+2 and graph["next"]==end+1
                and graph["plastic"]==stats["training"]["plastic"]
                and graph["sha256"]==data["checkpoints"][arm]==journal.fingerprint(path/(arm+".nvm"))
                and stats["trace"]==journal.fingerprint(path/(arm+"-learn.json.gz")),
                f"different {arm} checkpoint or trace")
    return path/"x0.nvm",data["checkpoints"]["x0"]


def inputs(lab,name,work):
    work.mkdir()
    rec,meta,streams,_ = field_score.stimulus_set(lab,name,work)
    rec.binary = lab/"09/echo-stop"
    reference = lab/"09/field"
    report = json.loads((reference/f"audit-{rec.seed}.json").read_text())
    require(report["parent_journal"]==meta["hashes"]["journal.jsonl"]
            and report["calibration_journal"]==rec.meta["hashes"]["journal.jsonl"]
            and report["journal"]==journal.fingerprint(reference/name/"journal.jsonl")
            and report["seed"]==rec.seed==meta["seed"] and report["layout"]==meta["layout"],
            "unmatched E9b image reference")
    texts = report["pixels"]["displays"]
    require(all(texts[s or ""]==digest for s,digest in rec.templates.items()),
            "inconsistent calibration images")
    for arm,count,lag in STAGES:
        examples = ([("x","d"),("xx","a")] if arm=="wrong" else [("x","a"),("xx","d")])
        if arm=="wrong" and meta["layout"]=="reverse":
            examples.reverse()
        schedule = examples*(count//2) if lag else [(None,None)]*count
        require([(r["cue"],r["example"]) for r in streams[arm]]==schedule,"wrong exposure sequence")
        for r in streams[arm]:
            cue = r["cue"] or ""
            require([r[k] for k in mixed_score.FIELDS]==[texts[s] for s in ("","",cue,cue+(r["example"] or ""))]
                    and r["feedback"] is None,"different historical exposure")
    return rec,meta,streams,texts


def audit_batch(check,state,carry,arm,rows,original):
    """Rebuild the direct and two-hop impulses from the guest RGB bytes at the E9b times."""
    phase = "free" if arm=="base" else "lesson"
    require(len(rows)==len(original),"incomplete training")
    if phase=="free":
        require(relative_arrivals(rows)==relative_arrivals(original),"different background impulses")
    for item,source in zip(rows,original,strict=True):
        net = item["net"]
        row = dict(item,i=state.end+1,phase=phase,arm=arm,port=net["choice"],example=source["example"])
        lesson_audit.verify_motor(row,check.table)
        cue = source["cue"] or ""
        views = [[],check.sensors("",cue),check.sensors(cue,cue+(source["example"] or ""))]
        effect = check.sensors("",row["sent"] or "")
        field.check_impulses(row,views,effect,check.outgoing)
        carry = field.motor(row,state.edges,carry)
        state.advance(net)
        require(net["neurons"]==field.EXTRA+check.width and net["synapses"]==len(check.fixed)+len(state.edges)
                and net["edges"]==[sum(p==i for s,p in state.edges) for i in (0,1)],"different topology")
        check.totals.update({phase:1,"potentials":2,"spikes":len(net["spikes"])})
    return carry


def build(context,pair,dest):
    rec,meta,streams,texts = context
    run = partial(process,field=pair)
    check = Numerical(rec.table,rec.binary,rec.files,texts,width=pair[0],wiring=pair[1])
    state,carry = field.Plasticity(),[]
    binary = journal.fingerprint(rec.binary)
    source = rec.seed
    branches,checkpoints = {},{}
    for arm,count,lag in STAGES:
        target = dest/(arm+".nvm")
        original = streams[arm]
        if lag is None:
            rows = mixed_score.free(rec,source,target,count,run=run)
        else:
            rows = field_score.teach(rec,source,target,run,original,lag)
            require(journal.fingerprint(source)==checkpoints[source.stem],"modified parent checkpoint")
        carry = audit_batch(check,state,carry,arm,rows,original)
        checkpoints[arm] = journal.fingerprint(target)
        graph = check.inspect(target,checkpoints[arm],state)
        trace = field_score.store_trace(dest,arm+"-learn",rows)
        branches[arm] = dict(training=field_score.exposure(rows,original),lag=lag,trace=trace,graph=graph)
        source = target
    require(binary==journal.fingerprint(rec.binary),"binary changed during birth")
    journal.store(dest/"results.json",dict(seed=rec.seed,layout=meta["layout"],hidden=pair[0],wiring=pair[1],
                  binary=binary,journal=meta["hashes"]["journal.jsonl"],calibration=rec.meta["hashes"]["journal.jsonl"],
                  checkpoints=checkpoints,branches=branches,totals=check.totals))


def publish(lab,name,pair,context):
    dest = folder(lab,name,pair)
    if not dest.exists():
        dest.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=dest.parent) as temp:
            path = Path(temp)
            build(context,pair,path)
            require(not dest.exists(),"birth destination appeared during run")
            path.rename(dest)
    return verified(lab,name,pair)


def run(lab,jobs):
    require(1<=jobs<=4,"invalid worker count")
    with TemporaryDirectory() as temp:
        data = {n:inputs(lab,n,Path(temp)/n) for n in mixed_score.NAMES}
        cases = [(n,p) for p in (GUEST,*(p for p in PAIRS if p!=GUEST)) for n in mixed_score.NAMES]
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = {pool.submit(publish,lab,n,p,data[n]):(n,p) for n,p in cases}
            for job in as_completed(futures):
                path,sha = job.result()
                print(*futures[job],path.name,sha,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.jobs)
