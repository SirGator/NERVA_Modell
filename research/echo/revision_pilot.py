"""E10 pilot. Replay the archived E8b R demonstrations against E9f checkpoints."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache, partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import field_audit as field
from . import lesson_audit, marker_compare, mixed_score, stop_audit, stop_birth
from .audit import require
from .lesson import process
from .lesson_score import Replay
from .transfer_audit import WINDOW, archive

GAPS = (300,450,600)
ARMS = ("alternate","ad","da")
DOSES = (12,36,96)
ORIGINS = ("K","base")
PAIR = stop_birth.GUEST
RUN = partial(process,field=PAIR)


def presentation(seed,arm,j):
    require(seed in (7811,7813) and arm in ARMS and type(j) is int and 0<=j<DOSES[-1],
            "unknown dose or condition")
    if arm=="alternate":
        arm = "ad" if (j+int(seed==7813))%2==0 else "da"
    return tuple(arm)


def classification(before,after):
    require(set(before)==set(after)==set("ad") and all(v in (None,"a","d")
            for r in (before,after) for v in r.values()),"invalid answers")
    return dict(reversed=[c for c in "ad" if before[c]==c and after[c] not in (c,None)],
                silent=[c for c in "ad" if after[c] is None],
                correct=[c for c in "ad" if after[c]==c])


def check_packet(check,state,row,gap,carry,cache):
    """The lag moves the cue only. Sample the two analog motor cells at +620 us."""
    net = row["net"]
    start = state.end+1
    cue,example = row["cue"],row["example"]
    r = dict(row,i=start,phase="lesson",port=net["choice"])
    require((net["start"],net["end"])==(start,start+WINDOW-1),"wrong lesson time")
    lesson_audit.verify_motor(r,check.table)
    views = [[],check.sensors("",cue),check.sensors(cue,cue+example)]
    effect = check.sensors("",row["sent"] or "")
    require(net["views"]==views and net["active"]==views[1] and net["consequence"]==effect,
            "different sensory channels")
    key = cue,example,gap,r["port"]
    pattern = [(t-start,s) for t,s in net["spikes"]]
    if key not in cache:
        direct = [(t,s) for t,s in net["spikes"] if s<field.EXTRA]
        lesson_audit.check_spikes(dict(r,net=dict(net,spikes=direct)),views,effect,gap=gap)
        hidden = sorted((t,s) for t,s in net["spikes"] if s>=field.EXTRA)
        require(hidden==field.field_spikes(check.outgoing,[(t,s) for t,s in direct if s<field.COPY]),
                "different projection impulses")
        cache[key] = pattern
    require(pattern==cache[key],"different spike identities or timing")
    field.motor(r,state.edges,carry)
    state.advance(net)
    require(net["neurons"]==field.EXTRA+PAIR[0] and net["synapses"]==len(check.fixed)+len(state.edges)
            and net["edges"]==[sum(p==i for s,p in state.edges) for i in (0,1)],"different topology")


def step(rec,texts,decide,observe,cue,example=None):
    screens = [texts[s] for s in ("","",cue,cue+(example or ""))]
    sent,net = rec.step(decide,observe,screens)
    return dict(cue=cue,example=example,sent=sent,answer=rec.templates[sent],net=net)


def probe(rec,check,source,state,carry):
    rows = []
    with RUN(rec.binary,source,"blind") as (decide,observe,_):
        for j,cue in enumerate("ad"):
            row = step(rec,check.texts,decide,observe,cue)
            check.packet(row,state,"blind",state.end+1+j*WINDOW,carry if j==0 else [],cue=cue)
            rows.append(row)
    result = dict(replies={r["cue"]:r["sent"] for r in rows},
                  drive={r["cue"]:r["net"]["drive"] for r in rows})
    return result,rows


def origins(lab,name,rec,check):
    """Recover pending plasticity and residual free current from the true parents."""
    source,x0,state = stop_audit.history(lab,name,PAIR)
    birth = json.loads((source.parent/"results.json").read_text())
    root = lab/"09/stop"
    folder = root/"scale"/name/stop_birth.label(*PAIR)
    stats = json.loads((folder/"results.json").read_text())
    audit = json.loads((root/f"audit-{rec.seed}.json").read_text())
    meta,rows = archive(root/name,journal.fingerprint(rec.binary))
    branch = stats["branches"]["K"]
    path = folder/"K.nvm"
    require(stats["initial"]==x0==meta["checkpoints"]["x0"] and stats["binary"]==meta["binary"]
            and meta["birth"]==stats["birth"]==journal.fingerprint(source.parent/"results.json")
            and audit["journal"]==meta["hashes"]["journal.jsonl"] and stop_audit.schedule(meta,rows)==rec.table
            and all(meta[k]==rec.meta[k] for k in ("iso","seed","layout","blank","templates"))
            and branch["state"]==meta["checkpoints"]["K"]==journal.fingerprint(root/name/"K.nvm"),
            "wrong E9f ancestry")
    trace = marker_compare.load(folder/"K.json.gz",branch["trace"])["history"]
    actual = [r for r in rows if r["arm"]=="K" and r["phase"]=="lesson"]
    require(len(trace)==len(actual)==32 and all(all(r[k]==a[k] for k in r)
            for r,a in zip(trace,actual,strict=True)),"K differs from recorded learning")
    for r in trace:
        state.advance(r["net"])
    graph = check.inspect(path,branch["state"],state)
    require(graph==audit["checkpoints"]["K"] and state.end==100*WINDOW,"wrong K state")
    data = {"K":(path,state,[],graph)}
    base,carry = field.Plasticity(),[]
    prior = birth["branches"]["base"]
    for row in marker_compare.load(source.parent/"base-learn.json.gz",prior["trace"]):
        carry = check.packet(row,base,"free",base.end+1,carry)
    path = source.parent/"base.nvm"
    graph = check.inspect(path,birth["checkpoints"]["base"],base)
    require(graph==prior["graph"] and base.end==32*WINDOW,"wrong base state")
    data["base"] = path,base,carry,graph
    return data,dict(guest=meta["hashes"]["journal.jsonl"],birth=stats["birth"],
                     scale=journal.fingerprint(folder/"results.json"))


@lru_cache(maxsize=2)
def inputs(lab,name,work):
    folder = lab/"08/long"/name
    cache = work/f"{os.getpid()}-{name}"
    cache.mkdir()
    rec = Replay(lab/"08/echo",folder,cache)
    rec.binary = lab/"09/echo-stop"
    audit = json.loads((folder.parent/f"audit-{rec.seed}.json").read_text())
    require(audit["journal"]==rec.meta["hashes"]["journal.jsonl"] and audit["mislead"]==12,
            "wrong E8b recording")
    texts = {c:audit["pixels"]["displays"][c] for c in ("","a","d","ad","da")}
    require(len(set(texts.values()))==5 and all(texts[c or ""]==v for c,v in rec.templates.items())
            and len(rec.training["R"])==12,"ambiguous or missing physical effects")
    for j,row in enumerate(rec.training["R"]):
        cue,example = presentation(rec.seed,"alternate",j)
        require((row["cue"],row["example"])==(cue,example) and row["feedback"] is None
                and [row[k] for k in mixed_score.FIELDS]==[texts[s] for s in ("","",cue,cue+example)],
                "changed E8b demonstration")
    check = marker_compare.Numerical(rec.table,rec.binary,rec.files,texts,width=PAIR[0],wiring=PAIR[1])
    starts,proof = origins(lab,name,rec,check)
    proof.update(screens=texts,e8b=audit["journal"],binary=journal.fingerprint(rec.binary))
    return rec,check,starts,proof


def measure(lab,work,dest,name,origin,arm,gap):
    rec,check,starts,proof = inputs(lab,name,work)
    source,initial,carry,graph = starts[origin]
    state = marker_compare.copy_state(initial)
    folder = dest/name/origin/f"{arm}-{gap}"
    folder.mkdir(parents=True)
    before,baseline = probe(rec,check,source,state,carry)
    digest = graph["sha256"]
    blocks,tests,graphs,cache = [],{"0":before},{"0":graph},{}
    last = 0
    for end in DOSES:
        target = folder/f"{end}.nvm"
        history = []
        with RUN(rec.binary,source,"lesson",target,lag=gap) as (decide,observe,_):
            for j in range(last,end):
                cue,example = presentation(rec.seed,arm,j)
                row = step(rec,check.texts,decide,observe,cue,example)
                check_packet(check,state,row,gap,carry if j==0 else [],cache)
                history.append(row)
        require(journal.fingerprint(source)==digest,"modified parent")
        digest = journal.fingerprint(target)
        graphs[str(end)] = check.inspect(target,digest,state)
        test,blind = probe(rec,check,target,state,[])
        require(journal.fingerprint(target)==digest,"probe changed a checkpoint")
        tests[str(end)] = dict(**test,**classification(before["replies"],test["replies"]))
        blocks.append(dict(dose=end,lesson=history,blind=blind))
        last,source = end,target
    path = folder/"trace.json.gz"
    journal.store(path,dict(baseline=baseline,blocks=blocks))
    data = dict(seed=rec.seed,table=rec.table,hidden=PAIR[0],wiring=PAIR[1],origin=origin,arm=arm,
                lag=gap,graphs=graphs,tests=tests,trace=journal.fingerprint(path),**proof)
    journal.store(folder/"results.json",data)
    return data


def run(lab,jobs):
    dest = lab/"10/pilot"
    binary = journal.fingerprint(lab/"09/echo-stop")
    require(1<=jobs<=4 and not dest.exists(),"invalid job count or existing output")
    dest.mkdir(parents=True)
    cases = [(name,origin,arm,gap) for origin in ORIGINS for gap in GAPS
             for arm in ARMS for name in mixed_score.NAMES]
    reports = {}
    with TemporaryDirectory() as work, ProcessPoolExecutor(max_workers=jobs) as pool:
        tasks = {pool.submit(measure,lab,Path(work),dest,*case):case for case in cases}
        for task in as_completed(tasks):
            data = task.result()
            reports[tasks[task]] = data
            print(*tasks[task],["".join(v or "-" for v in t["replies"].values())
                                 for t in data["tests"].values()],flush=True)
    require(len({tuple(d["screens"].items()) for d in reports.values()})==1 and
            {d["binary"] for d in reports.values()}=={binary}=={journal.fingerprint(lab/"09/echo-stop")},
            "different guest screens or binary")
    for name in mixed_score.NAMES:
        for origin in ORIGINS:
            first = [d["tests"]["0"] for case,d in reports.items() if case[:2]==(name,origin)]
            require(all(t==first[0] for t in first),"inconsistent initial blind probe")
    journal.store(dest/"results.json",dict(exploratory=True,cases=[reports[c] for c in cases]))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.jobs)
