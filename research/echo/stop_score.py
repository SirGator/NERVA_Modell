"""E9f. Frozen tests before, after and at matched elapsed times for all teaching policies."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import cursor_audit, delay, delay_score, mixed_score, stop, stop_birth
from .audit import require
from .lesson import process
from .transfer_audit import FROZEN, restore

GROUPS = dict(mixed_score.GROUPS,novel_single=tuple(c for c in stop.NEW if len(c.strip())==1),
              novel_double=tuple(c for c in stop.NEW if len(c.strip())==2),novel_mixed=stop.MIXED)


def scores(replies):
    require(set(replies)==set(stop.DISPLAYS) and all(v in ("a","d",None) for v in replies.values()),
            "incomplete or invalid E9f probe")
    hits = {k:sum(replies[c]==stop.expected(c) for c in group) for k,group in GROUPS.items()}
    old = sum(hits[k] for k in ("single","double","mixed"))
    new = sum(hits[k] for k in ("novel_single","novel_double","novel_mixed"))
    return dict(hits=hits,old=old,new=new,complete=new==28,replies=replies,
                unscored=[replies[" "],replies["  "]],silent=sum(v is None for v in replies.values()))


def first_probe(folder,seed):
    """Pin the complete S prefix, independent of any later appends to the guest journal."""
    probe,digest = [],sha256()
    with (folder/"journal.jsonl").open("rb") as stream:
        for i,line in enumerate(stream):
            require(line.endswith(b"\n"),"unfinished journal line")
            digest.update(line)
            row = json.loads(line)
            require(row["arm"]=="S" and row["i"]==i,"different first branch")
            if row["phase"]=="blind":
                require(row["j"]==len(probe) and row["feedback"] is None and row["example"] is None
                        and row["before"]==row["after"] and row["stimulus"]==row["demonstration"]
                        and all(row["net"][k]==0 for k in FROZEN),"unexpected first blind exposure")
                probe.append(row)
                if len(probe)==len(stop.DISPLAYS):
                    break
            else:
                require(row["phase"]=="lesson" and not probe,"interrupted S probe")
    require([r["cue"] for r in probe]==stop.probes(seed),"S probe not complete")
    return probe,digest.hexdigest()


def stable_images(folder,view):
    path = folder/"stable.jsonl"
    samples = list(map(json.loads,path.read_text().splitlines()))
    novel = [r for r in view if r["cue"] in stop.NEW+stop.MIXED]
    require(len(novel)==len(samples)==28,"missing stable exposure evidence")
    for record,r in zip(samples,novel,strict=True):
        series = record["samples"]
        require(record["cue"]==r["cue"] and len(series)==3 and all(k==r["stimulus"] for _,k in series)
                and r["t"]<series[0][0]<series[1][0]<series[2][0]==r["shown"],
                "inconsistent stable exposure")
    return journal.fingerprint(path)


def inputs(lab,name,work):
    rec,texts,_,_,_ = delay_score.inputs(lab,name,work)
    rec.binary = lab/"09/echo-stop"
    folder = lab/"09/stop"/name
    meta = json.loads((folder/"meta.json").read_text())
    source,initial = stop_birth.verified(lab,name,stop_birth.GUEST)
    require(meta["stop"] is True and meta["settled"] is True and meta["lead"]==delay.LIVE
            and meta["binary"]==journal.fingerprint(rec.binary)
            and all(meta[k]==rec.meta[k] for k in ("iso","seed","layout","blank","templates"))
            and meta["birth"]==journal.fingerprint(source.parent/"results.json")
            and meta["checkpoints"]["x0"]==initial==journal.fingerprint(folder/"x0.nvm"),
            "mismatched E9f image source")
    view,prefix = first_probe(folder,rec.seed)
    stable = stable_images(folder,view)
    for r in view:
        require(texts.setdefault(r["cue"],r["stimulus"])==r["stimulus"]
                and r["before"]==texts[""] and r["answer"]==texts[r["sent"] or ""],
                "changed complete screen")
    require(len(set(texts.values()))==len(texts),"ambiguous blind display")
    extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"]) for r in view]
    rec.files.update(restore(folder,view+extra,work/"stop"))
    cursor_audit.cursor_grid(texts,rec.files)
    return rec,texts,view,dict(screens={r["cue"]:r["stimulus"] for r in view},stable=stable,prefix=prefix)


def probe(rec,state,view,run):
    answers,records = {},[]
    with run(rec.binary,state,"blind") as (decide,observe,_):
        for row in view:
            sent,net = rec.step(decide,observe,[row[k] for k in mixed_score.FIELDS])
            require(all(net[k]==0 for k in FROZEN),"plasticity during probe")
            answers[row["cue"]] = sent
            records.append(dict(cue=row["cue"],sent=sent,net=net))
    return scores(answers),records


def teach(rec,texts,source,target,run,arm):
    visible = {v:k for k,v in rec.templates.items()}
    history = []
    with run(rec.binary,source,"lesson",target,lead=delay.LIVE) as (decide,observe,_):
        def perform(j,cue,example=None,feedback=None):
            symbol = feedback["text"] if feedback else ""
            screens = [texts[s] for s in ("",symbol,cue,cue+(example or ""))]
            sent,net = rec.step(decide,observe,screens)
            history.append(dict(j=j,cue=cue,example=example,feedback=feedback,
                                expected=stop.expected(cue),sent=sent,net=net))
            return visible[rec.templates[sent]]
        steps = stop.practice(arm,stop.BUDGET[arm],perform)
    require(steps==len(history),"inconsistent teaching duration")
    return history


def mastery(arm,history):
    """A first-choice success in the final window can satisfy S exactly at its limit."""
    require(0<len(history)<=stop.BUDGET[arm],"invalid stopping time")
    if arm=="S":
        passed = set()
        for j,r in enumerate(history):
            if r["feedback"] is None and r["example"] is None:
                if r["sent"]==stop.expected(r["cue"]):
                    passed.add(r["cue"])
                else:
                    passed.clear()
                if len(passed)==3:
                    require(j+1==len(history),"continued after mastery")
                    return True
    require(len(history)==stop.BUDGET[arm],"premature stop")
    return False


def measure(context,pair,source,initial,arm,dest):
    rec,texts,view,_ = context
    run = partial(process,field=pair)
    path = dest/(arm+".json.gz")
    if arm=="x0":
        base,rows = probe(rec,source,view,run)
        journal.store(path,rows)
        require(journal.fingerprint(source)==initial,"changed initial state")
        return dict(baseline=base,baseline_trace=journal.fingerprint(path)),None
    state = dest/(arm+".nvm")
    history = teach(rec,texts,source,state,run,arm)
    require(initial==journal.fingerprint(source),"changed parent")
    passed = mastery(arm,history)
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
        tests[str(end)],entry["blind"] = probe(rec,state,view,run)
        records.append(entry)
        last = end
    missing = 48-len(history)
    aligned,control = tests["0"],None
    if missing:
        target = dest/f"{arm}-aligned.nvm"
        actions = mixed_score.free(rec,dest/(arm+".nvm"),target,missing,run=run)
        require(actions==[r for b in records[1:] for r in b["free"]][:missing],"unmatched free prefix")
        aligned,blind = probe(rec,target,view,run)
        control = dict(step=missing,free=actions,blind=blind,sha256=journal.fingerprint(target))
    require(journal.fingerprint(dest/(arm+".nvm"))==digest,"changed teaching checkpoint")
    journal.store(path,dict(history=history,retention=records,aligned=control))
    stats = dict(tests=tests,state=digest,trace=journal.fingerprint(path),initial=initial,
                 examples=sum(r["example"] is not None for r in history),steps=len(history),
                 mastery=passed,aligned=aligned)
    return stats,history


def report(context,pair,source,initial,dest,results):
    rec,_,_,proof = context
    short,long = results["S"][1],results["L"][1]
    require(short==long[:len(short)],"S and L have different learning prefixes")
    base = results["x0"][0]
    branches = {a:dict(results[a][0],baseline=base["baseline"]) for a in stop.ARMS}
    data = dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],binary=journal.fingerprint(rec.binary),
                lead=delay.LIVE,initial=initial,birth=journal.fingerprint(source.parent/"results.json"),
                branches=branches,**proof,**base)
    journal.store(dest/"results.json",data)
    return [(v["steps"],v["examples"],v["tests"]["0"]["new"]) for v in branches.values()]


def run(lab,dest,jobs):
    require(1<=jobs<=16 and not dest.exists(),"invalid job count or existing output")
    binary = journal.fingerprint(lab/"09/echo-stop")
    with TemporaryDirectory() as temp:
        data = {n:inputs(lab,n,Path(temp)/n) for n in mixed_score.NAMES}
        require(len({tuple(sorted(v[3]["screens"].items())) for v in data.values()})==1,
                "different full-screen probes across guests")
        dest.mkdir(parents=True)
        cases = [(n,p) for p in (stop_birth.GUEST,*(p for p in stop_birth.PAIRS if p!=stop_birth.GUEST))
                 for n in mixed_score.NAMES]
        reports = {}
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            tasks = {}
            for name,pair in cases:
                source,initial = stop_birth.verified(lab,name,pair)
                folder = dest/name/stop_birth.label(*pair)
                folder.mkdir(parents=True)
                for arm in ("x0",*stop.ARMS):
                    job = pool.submit(measure,data[name],pair,source,initial,arm,folder)
                    tasks[job] = name,pair,source,initial,arm,folder
            for job in as_completed(tasks):
                name,pair,source,initial,arm,folder = tasks[job]
                batch = reports.setdefault((name,pair),{})
                batch[arm] = job.result()
                if len(batch)==4:
                    outcome = report(data[name],pair,source,initial,folder,batch)
                    print(name,pair,outcome,flush=True)
                    del reports[name,pair]
    require(binary==journal.fingerprint(lab/"09/echo-stop"),"binary changed")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
