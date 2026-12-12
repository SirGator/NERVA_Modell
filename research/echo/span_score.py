"""E14. Replay each population from its own first spontaneous action on measured RGB frames."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from observatory import journal
from . import contrast_score, grid, marker_compare, mixed_score, revision_score, span, stop_birth
from .audit import require
from .command_audit import visual_change
from .lesson import process
from .lesson_score import Replay
from .spacing_score import relative_arrivals
from .transfer_audit import FROZEN

PAIRS = tuple((n,w) for n in (4096,32768,65536,131072) for w in (101,102,103))
GUEST = span.GUEST
GROUPS = dict(identity="ad",trained=("x "," x","xx"),practice=span.TRAIN,fresh=span.FRESH,new=grid.FRESH)
DISPLAYS = ("",*span.DISPLAYS,*(c+span.expected(c) for c in span.TRAIN))


def label(count,wiring):
    require(type(count) is int and type(wiring) is int and (count,wiring) in PAIRS,"unknown E14 population")
    return f"n{count}-s{wiring}"


def digest(rows):
    return sha256(journal.compact(rows).encode()).hexdigest()


def prefix(folder,seed,known):
    """Stop at the end of B. Later lessons and tests never determine the replay material."""
    texts = {s:known[s] for s in DISPLAYS if s in known}
    require(len(texts)==57 and set(DISPLAYS)-set(texts)==set(span.FRESH),"wrong E13 references")
    sha = sha256()
    stable = (folder/"stable.jsonl").read_bytes()
    evidence = list(map(json.loads,stable.splitlines()))
    require(len(evidence)==36 and stable.endswith(b"\n"),"incomplete stable images")
    seen = 0
    base,blind = [],[]
    with (folder/"journal.jsonl").open("rb") as stream:
        for i,cue in enumerate([None]*32+list(span.probes(seed))):
            line = stream.readline()
            require(line.endswith(b"\n"),"incomplete E14 prefix")
            sha.update(line)
            row = json.loads(line)
            unit = ("base","free",i) if i<32 else ("B","blind",i-32)
            require((row["arm"],row["phase"],row["j"])==unit and row["i"]==i and row["cue"]==cue and
                    row["feedback"] is None and row["example"] is None,"different calibration or blind order")
            key = row["stimulus"]
            require(row["before"]==row["after"]==texts[""] and key==row["demonstration"]
                    and row["sent"] in (None,"a","d") and row["answer"]==texts[row["sent"] or ""],
                    "unexpected baseline, prompt or effect")
            revision_score.clock(row["net"],i)
            if i<32:
                base.append({k:row[k] for k in ("sent","net","noise")})
            else:
                require("noise" not in row and all(row["net"][k]==0 for k in FROZEN),
                        "learning or free input in B")
                blind.append({k:row[k] for k in ("cue","sent","net")})
            if cue in span.FRESH:
                sample = evidence[seen]
                seen += 1
                series = sample["samples"]
                require(sample["cue"]==cue and len(series)==3 and all(k==key for _,k in series)
                        and row["t"]<series[0][0]<series[1][0]<series[2][0]==row["shown"],
                        "unstable frame or different exposure time")
            require(texts.setdefault(cue or "",key)==key,"different shared screen")
    require(len(blind)==80 and seen==36 and len(texts)==len(set(texts.values()))==93,
            "ambiguous or missing E14 frames")
    info = dict(journal=sha.hexdigest(),stable=sha256(stable).hexdigest(),
                free=digest(base),blind=digest(blind),noise=relative_arrivals(base))
    return texts,info


def inputs(lab,name,work):
    root,old = lab/"14",lab/"13"
    folder = root/name
    binary = root/"echo-span"
    meta = json.loads((folder/"meta.json").read_text())
    seed = meta["seed"]
    report = json.loads((old/f"audit-{seed}.json").read_text())
    require(name==f'{seed}-{meta["layout"]}' and meta["span"] is True and
            (meta["hidden"],meta["wiring"])==GUEST and meta["binary"]==journal.fingerprint(binary)
            and meta["spacing"] is True and meta["lags"]==span.LAGS
            and meta["reference_journal"]==report["journal"]==journal.fingerprint(old/name/"journal.jsonl")
            and (report["seed"],report["layout"])==(seed,meta["layout"])
            and meta["checkpoints"]["base"]==journal.fingerprint(folder/"base.nvm"),"unmatched E14 source")
    texts,info = prefix(folder,seed,span.references(lab,meta))
    audit = root/f"audit-{seed}.json"
    if audit.exists():
        verified = json.loads(audit.read_text())
        require(verified["binary"]==meta["binary"] and verified["pixels"]["displays"]==texts and
                info["stable"]==meta["hashes"]["stable.jsonl"] and
                verified["journal"]==meta["hashes"]["journal.jsonl"]==journal.fingerprint(folder/"journal.jsonl")
                and verified["checkpoints"]["base"]["sha256"]==meta["checkpoints"]["base"],
                "different final E14 recording")
    work.mkdir(parents=True,exist_ok=True)
    files = {}
    for i,screen in enumerate(DISPLAYS):
        key = texts[screen]
        path = work/f"{i}.ppm"
        # Examples were shown in E13 D. Every other frame is from the new recording.
        source = folder if not screen or screen in span.DISPLAYS else old/name
        journal.restore_frame(source,key,path)
        files[key] = path
    templates = {c:texts[c or ""] for c in (None,"a","d")}
    require(templates[None]==meta["blank"] and all(templates[v]==k for k,v in meta["templates"].items()),
            "wrong physical effects")
    effects = {k:visual_change(files[templates[None]],files[v])["sensors"] for k,v in templates.items()}
    rec = SimpleNamespace(seed=seed,layout=meta["layout"],binary=binary,table="ad" if seed==7811 else "da",
                          files=files,templates=templates,effects=effects,base=meta["checkpoints"]["base"],**info)
    return rec,texts


def scores(replies):
    require(set(replies)==set(span.DISPLAYS) and all(v in ("a","d",None) for v in replies.values()),
            "incomplete E14 responses")
    totals = {k:sum(replies[c]==span.expected(c) for c in cues) for k,cues in GROUPS.items()}
    return dict(replies=replies,silent=sum(v is None for v in replies.values()),**totals)


def probe(rec,texts,source,run,offset):
    records = []
    with run(rec.binary,source,"blind") as (decide,observe,_):
        for j,cue in enumerate(span.probes(rec.seed)):
            sent,net = Replay.step(rec,decide,observe,[texts[s] for s in ("","",cue,cue)])
            revision_score.clock(net,offset+j)
            require(all(net[k]==0 for k in FROZEN) and net["consequence"]==rec.effects[sent],
                    "learning or unexpected blind effect")
            records.append(dict(cue=cue,sent=sent,net=net))
    return scores({r["cue"]:r["sent"] for r in records}),records


def lessons(rec,texts,source,target,run,arm):
    history = []
    visible = {v:k for k,v in rec.templates.items()}
    with run(rec.binary,source,"lesson",target,lag=span.LAGS[arm]) as (decide,observe,_):
        def perform(j,cue,example=None,feedback=None):
            require(j==len(history) and cue in span.TRAIN and example in (None,"a","d")
                    and feedback is None,"unexpected teaching cue")
            screens = [texts[s] for s in ("","",cue,cue+(example or ""))]
            sent,net = Replay.step(rec,decide,observe,screens)
            revision_score.clock(net,32+j)
            require(net["consequence"]==rec.effects[sent],"different action effect")
            history.append(dict(cue=cue,example=example,sent=sent,net=net))
            return visible[rec.templates[sent]]
        span.practice(arm,span.BUDGET,perform)
    require(len(history)==24,"wrong lesson duration")
    return history


def verify_birth(lab,name,pair,initial,records):
    """E9f used the same two-channel initialization at these two widths."""
    if pair not in stop_birth.PAIRS:
        return
    path,_ = stop_birth.verified(lab,name,pair)
    old = json.loads((path.parent/"results.json").read_text())
    rows = marker_compare.load(path.parent/"base-learn.json.gz",old["branches"]["base"]["trace"])
    require(initial==old["checkpoints"]["base"] and records==rows,"different E9f free calibration")


def birth(lab,name,rec,texts,pair,folder):
    run = partial(process,field=pair)
    state = folder/"base.nvm"
    records = contrast_score.free(rec,rec.seed,state,run,32,0)
    initial = journal.fingerprint(state)
    require(relative_arrivals(records)==rec.noise and all(r["net"]["neurons"]==1156+pair[0] for r in records),
            "different initial background or population")
    verify_birth(lab,name,pair,initial,records)
    logs = folder/"base.json.gz"
    journal.store(logs,records)
    baseline,blind = probe(rec,texts,state,run,32)
    if pair==GUEST:
        require(initial==rec.base and digest(records)==rec.free and digest(blind)==rec.blind,
                "different calibration or B in recorded population")
    require(initial==journal.fingerprint(state),"B changed base")
    path = folder/"B.json.gz"
    journal.store(path,blind)
    return dict(seed=rec.seed,layout=rec.layout,hidden=pair[0],wiring=pair[1],
                binary=journal.fingerprint(rec.binary),journal=rec.journal,stable=rec.stable,screens=texts,
                initial=initial,calibration=journal.fingerprint(logs),baseline=baseline,trace=journal.fingerprint(path))


def branch(rec,texts,pair,folder,initial,arm):
    run = partial(process,field=pair)
    source = folder/"base.nvm"
    target = folder/f"{arm}.nvm"
    if arm=="F":
        history = contrast_score.free(rec,source,target,run,24,32)
    else:
        history = lessons(rec,texts,source,target,run,arm)
    require(initial==journal.fingerprint(source),"changed base")
    sha = journal.fingerprint(target)
    immediate,blind = probe(rec,texts,target,run,56)
    last = folder/f"{arm}-60.nvm"
    actions = contrast_score.free(rec,target,last,run,60,56)
    later = journal.fingerprint(last)
    after,delayed = probe(rec,texts,last,run,116)
    require(sha==journal.fingerprint(target) and later==journal.fingerprint(last),"changed checkpoint")
    path = folder/f"{arm}.json.gz"
    journal.store(path,dict(history=history,blind=blind,free=actions,delayed=delayed))
    count = sum(r.get("example") is not None for r in history)
    require(count<=12 if arm=="H" else count==(24 if arm in ("D","L") else 0),"different lesson dose")
    stats = dict(state=sha,late=later,examples=count,tests={"0":immediate,"60":after},trace=journal.fingerprint(path))
    return stats,relative_arrivals((history+actions)[:60] if arm=="F" else actions),digest(history[:12])


def run(lab,dest,jobs):
    require(1<=jobs<=6 and not dest.exists(),"invalid job count or existing output")
    binary = journal.fingerprint(lab/"14/echo-span")
    cache = Path("/dev/shm")
    with TemporaryDirectory(dir=cache if cache.is_dir() else None) as temp:
        data = {n:inputs(lab,n,Path(temp)/n) for n in mixed_score.NAMES}
        require(len({tuple(sorted(v[1].items())) for v in data.values()})==1,"different full guest images")
        dest.mkdir(parents=True)
        pairs = sorted(PAIRS,key=lambda p:(p!=GUEST,-p[0],p[1]))
        jobs_by_arm,reports = {},{}
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            births = {}
            for pair in pairs:
                for name in mixed_score.NAMES:
                    folder = dest/name/label(*pair)
                    folder.mkdir(parents=True)
                    births[folder] = pool.submit(birth,lab,name,*data[name],pair,folder)
            # Each worker holds at most one arm. The parent only collects hashes,
            # response summaries and the small background arrival lists.
            for folder,job in births.items():
                report = job.result()
                reports[folder] = report,{},[],{}
                pair = report["hidden"],report["wiring"]
                for arm in span.ARMS:
                    future = pool.submit(branch,*data[folder.parent.name],pair,folder,report["initial"],arm)
                    jobs_by_arm[future] = folder,arm
            for job in as_completed(jobs_by_arm):
                folder,arm = jobs_by_arm[job]
                report,arms,noise,first = reports[folder]
                stats,background,first[arm] = job.result()
                arms[arm] = stats
                noise.append(background)
                if len(arms)==len(span.ARMS):
                    require(all(b==noise[0] for b in noise),"different free background")
                    require(first["H"]==first["N"],"different first unaided round")
                    report["branches"] = {a:arms[a] for a in span.ARMS}
                    journal.store(folder/"results.json",report)
                    print(folder.parent.name,folder.name,report["baseline"]["fresh"],
                          [(arms[a]["examples"],arms[a]["tests"]["0"]["fresh"]) for a in span.ARMS],flush=True)
    require(binary==journal.fingerprint(lab/"14/echo-span"),"changed binary")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=6)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
