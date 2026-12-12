"""E10. Matched spontaneous trajectories with own, cleared or block-shifted guest effects."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from observatory import journal
from . import mixed_score, revision, stop, stop_audit, stop_birth
from .audit import require
from .command_audit import visual_change
from .lesson import process
from .lesson_score import Replay
from .spacing_score import relative_arrivals
from .transfer_audit import FROZEN, WINDOW, archive

INTERVALS = (16,64,256,512)
ARMS = ("V","C","Y")
TRAINED = ("x "," x","xx")


def inputs(lab,name,work):
    """Restore the 39 unique, full-size RGB frames once, before parallel replay."""
    root = lab/"09/stop"
    binary = lab/"09/echo-stop"
    folder = root/name
    old,rows = archive(folder,journal.fingerprint(binary))
    table = stop_audit.schedule(old,rows)
    seed = old["seed"]
    long = lab/"08/long"/name
    first = json.loads((long/"meta.json").read_text())
    require(name==f'{seed}-{old["layout"]}' and all(first[k]==old[k]
            for k in ("iso","seed","layout","blank","templates")),"incompatible recordings")
    meta = dict(old,parent_journal=old["hashes"]["journal.jsonl"],
                reference_journal=journal.fingerprint(long/"journal.jsonl"))
    texts = revision.references(lab,meta)
    require(len(texts)==39,"wrong number of full images")
    files = {}
    work.mkdir(parents=True,exist_ok=True)
    for i,(text,digest) in enumerate(texts.items()):
        path = work/f"{i}.ppm"
        journal.restore_frame(long if text in ("ad","da") else folder,digest,path)
        files[digest] = path
    templates = {c:texts[c or ""] for c in (None,"a","d")}
    effects = {k:visual_change(files[templates[None]],files[v])["sensors"] for k,v in templates.items()}
    rec = SimpleNamespace(seed=seed,binary=binary,table=table,files=files,templates=templates,effects=effects)
    comparison = json.loads((root/"comparison.json").read_text())
    parents = {}
    for pair in stop_birth.PAIRS:
        path = root/"scale"/name/stop_birth.label(*pair)
        info = path/"results.json"
        sha = journal.fingerprint(info)
        stats = json.loads(info.read_text())
        parent = path/"K.nvm"
        digest = journal.fingerprint(parent)
        case, = [r for r in comparison["cases"] if (r["seed"],r["hidden"],r["wiring"])==(seed,*pair)]
        require(case["source"]==sha and stats["binary"]==old["binary"]
                and digest==stats["branches"]["K"]["state"]==case["arms"]["K"]["graphs"]["0"]["sha256"]
                and all(stats["screens"][c]==texts[c] for c in revision.DISPLAYS),"different E9f source")
        if pair==revision.GUEST:
            require(digest==old["checkpoints"]["K"]==journal.fingerprint(folder/"K.nvm"),
                    "recorded K does not match replay")
        parents[pair] = parent,digest,sha
    return rec,texts,parents


def scores(replies):
    require(set(replies)==set(revision.DISPLAYS) and all(v in (None,"a","d") for v in replies.values()),
            "incomplete probe")
    def hits(cues):
        return sum(replies[c]==revision.expected(c) for c in cues)
    return dict(replies=replies,silent=sum(v is None for v in replies.values()),identity=hits("ad"),
                trained=hits(TRAINED),new=hits(stop.NEW+stop.MIXED))


def clock(net,offset):
    require((net["start"],net["end"])==(offset*WINDOW+1,(offset+1)*WINDOW),"wrong model clock")


def probe(rec,texts,source,run,offset):
    rows = []
    with run(rec.binary,source,"blind") as (decide,observe,_):
        for j,cue in enumerate(revision.probes(rec.seed)):
            sent,net = Replay.step(rec,decide,observe,[texts[s] for s in ("","",cue,cue)])
            clock(net,offset+j)
            require(all(net[k]==0 for k in FROZEN) and net["consequence"]==rec.effects[sent],
                    "learning or unexpected blind effect")
            rows.append(dict(cue=cue,sent=sent,net=net))
    return scores({r["cue"]:r["sent"] for r in rows}),rows


def teach(rec,texts,pair,parent,folder,pilot):
    source,initial,sha = parent
    run = partial(process,field=pair)
    base,before = probe(rec,texts,source,run,100)
    state = folder/"W.nvm"
    history = []
    with run(rec.binary,source,"lesson",state,lag=revision.GAP) as (decide,observe,_):
        for j in range(revision.DOSE):
            cue,example = revision.demonstration(rec.seed,j)
            sent,net = Replay.step(rec,decide,observe,[texts[s] for s in ("","",cue,cue+example)])
            clock(net,100+j)
            require(net["consequence"]==rec.effects[sent],"different action effect")
            history.append(dict(cue=cue,example=example,sent=sent,net=net))
    digest = journal.fingerprint(state)
    wrong,after = probe(rec,texts,state,run,136)
    require(initial==journal.fingerprint(source) and digest==journal.fingerprint(state),"modified checkpoint")
    if pair==revision.GUEST:
        require(digest==journal.fingerprint(pilot/"36.nvm"),"did not replicate the split pilot")
    path = folder/"W.json.gz"
    journal.store(path,dict(baseline=before,history=history,blind=after))
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],binary=journal.fingerprint(rec.binary),
                source=sha,initial=initial,state=digest,screens=texts,trace=journal.fingerprint(path),
                baseline=base,wrong=wrong)


def shift(effects):
    require(len(effects)>0 and all(k in ("a","d",None) for k in effects),"invalid donor block")
    return effects[-1:]+effects[:-1]


def free(rec,source,target,run,arm,last,end,donor,*,offset=136):
    require(arm in ARMS and (len(donor)==end-last if arm=="Y" else not donor),"wrong donor interval")
    blank = rec.files[rec.templates[None]]
    rows = []
    with run(rec.binary,source,"free",target) as (decide,observe,_):
        for i in range(end-last):
            action = decide(blank,blank,blank,blank)
            port = action["choice"]
            sent = rec.table[port] if port is not None else None
            shown = sent if arm=="V" else None if arm=="C" else donor[i]
            net = observe(rec.files[rec.templates[shown]])
            clock(net,offset+last+i)
            require(net["choice"]==port and net["views"]==[[],[],[]]
                    and net["consequence"]==rec.effects[shown] and action["noise"]["at"]==net["start"]+10000,
                    "changed spontaneous choice, clock or effect")
            rows.append(dict(sent=sent,shown=shown,noise=action["noise"],net=net))
    return rows


def branch(rec,texts,pair,folder,digest,arm,donors=()):
    run = partial(process,field=pair)
    source = folder/"W.nvm"
    last = 0
    tests,records,visible = {},[],[]
    for i,end in enumerate(INTERVALS):
        target = folder/f"{arm}-{end}.nvm"
        donor = shift(donors[i]) if arm=="Y" else []
        actions = free(rec,source,target,run,arm,last,end,donor)
        require(journal.fingerprint(source)==digest,"changed branch parent")
        digest = journal.fingerprint(target)
        tests[str(end)],blind = probe(rec,texts,target,run,136+end)
        require(journal.fingerprint(target)==digest,"modified state during blind test")
        records.append(dict(step=end,free=actions,blind=blind,sha256=digest))
        visible.append([r["shown"] for r in actions])
        source,last = target,end
    path = folder/(arm+".json.gz")
    journal.store(path,records)
    noise = [relative_arrivals(b["free"]) for b in records]
    return dict(tests=tests,trace=journal.fingerprint(path)),visible,noise


def continuation(rec,texts,pair,folder,digest,arm):
    stats,visible,noise = branch(rec,texts,pair,folder,digest,arm)
    result = {arm:stats}
    if arm=="V":
        result["Y"],_,background = branch(rec,texts,pair,folder,digest,"Y",visible)
        require(noise==background,"different Y spontaneous input")
    return result,noise


def run(lab,dest,jobs):
    require(1<=jobs<=8 and not dest.exists(),"invalid job count or existing output")
    binary = journal.fingerprint(lab/"09/echo-stop")
    # Keep the original P6 files on a local memory filesystem where available.
    cache = Path("/dev/shm")
    with TemporaryDirectory(dir=cache if cache.is_dir() else None) as temp:
        data = {n:inputs(lab,n,Path(temp)/n) for n in mixed_score.NAMES}
        require(len({tuple(d[1].items()) for d in data.values()})==1,"different full guest images")
        dest.mkdir(parents=True)
        pairs = sorted(stop_birth.PAIRS,key=lambda p:(-p[0],p[1]))
        cases = [(n,p) for p in pairs for n in mixed_score.NAMES]
        reports,waiting,tasks = {},{},{}
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            for name,pair in cases:
                rec,texts,parents = data[name]
                folder = dest/name/stop_birth.label(*pair)
                folder.mkdir(parents=True)
                pilot = lab/"10/pilot"/name/"K/alternate-600"
                waiting[name,pair] = folder,pool.submit(teach,rec,texts,pair,parents[pair],folder,pilot)
            for name,pair in cases:
                folder,job = waiting[name,pair]
                report = job.result()
                rec,texts,_ = data[name]
                print(name,pair,"B/W",report["baseline"]["identity"],report["wrong"]["identity"],flush=True)
                reports[name,pair] = report,{},[]
                for arm in ("V","C"):
                    task = pool.submit(continuation,rec,texts,pair,folder,report["state"],arm)
                    tasks[task] = name,pair,folder
            for task in as_completed(tasks):
                name,pair,folder = tasks[task]
                report,arms,noise = reports[name,pair]
                new,background = task.result()
                arms.update(new)
                noise.append(background)
                if len(arms)==len(ARMS):
                    require(noise[0]==noise[1],"different C spontaneous input")
                    report["branches"] = {a:arms[a] for a in ARMS}
                    journal.store(folder/"results.json",report)
                    print(name,pair,"V/C/Y",[arms[a]["tests"]["64"]["identity"] for a in ARMS],flush=True)
    require(binary==journal.fingerprint(lab/"09/echo-stop"),"changed binary")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=6)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
