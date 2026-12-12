"""E15. Resume independent ordered branches from E14 calibration, with frozen probes as leaves."""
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
from . import contrast_score, fork, marker_compare, mixed_score, revision_score, span_score
from .audit import require
from .command_audit import visual_change
from .lesson import process
from .lesson_score import Replay
from .spacing_score import relative_arrivals
from .transfer_audit import FROZEN

PAIRS,GUEST,label = span_score.PAIRS,span_score.GUEST,span_score.label
GROUPS = dict(identity="ad",practice=fork.TRAIN,fresh=fork.FRESH)
DISPLAYS = ("",*fork.DISPLAYS,*(c+fork.expected(c) for c in fork.TRAIN))


def prefix(folder,seed,known):
    """Only Z is needed to register the new images. Ignore later appends to the journal."""
    texts = dict(known)
    require(set(texts)==set(DISPLAYS)-set(fork.FRESH) and len(texts)==15,"wrong E14 references")
    sha = sha256()
    stable = (folder/"stable.jsonl").read_bytes()
    evidence = list(map(json.loads,stable.splitlines()))
    require(len(evidence)==36 and stable.endswith(b"\n"),"incomplete stable images")
    seen,blind = 0,[]
    with (folder/"journal.jsonl").open("rb") as stream:
        for i,cue in enumerate(fork.probes(seed)):
            line = stream.readline()
            require(line.endswith(b"\n"),"incomplete E15 prefix")
            sha.update(line)
            row = json.loads(line)
            require((row["arm"],row["phase"],row["j"],row["i"],row["cue"])==("Z","blind",i,i,cue)
                    and row["feedback"] is None and row["example"] is None and "noise" not in row
                    and all(row["net"][k]==0 for k in FROZEN),"wrong baseline or external help")
            key = row["stimulus"]
            require(row["before"]==row["after"]==texts[""] and key==row["demonstration"]
                    and row["sent"] in (None,"a","d") and row["answer"]==texts[row["sent"] or ""],
                    "unexpected baseline, prompt or effect")
            revision_score.clock(row["net"],32+i)
            blind.append({k:row[k] for k in ("cue","sent","net")})
            if cue in fork.FRESH:
                sample = evidence[seen]
                seen += 1
                series = sample["samples"]
                require(sample["cue"]==cue and len(series)==3 and all(k==key for _,k in series)
                        and row["t"]<series[0][0]<series[1][0]<series[2][0]==row["shown"],
                        "unstable frame or different exposure time")
            require(texts.setdefault(cue,key)==key,"different shared screen")
    require(len(blind)==44 and seen==36 and len(texts)==len(set(texts.values()))==51,
            "ambiguous or missing E15 frames")
    return texts,dict(journal=sha.hexdigest(),stable=sha256(stable).hexdigest(),blind=span_score.digest(blind))


def parents(lab,name,meta):
    root = lab/"14"
    cases = json.loads((root/"comparison.json").read_text())["cases"]
    result = {}
    for pair in PAIRS:
        folder = root/"scale"/name/label(*pair)
        info = folder/"results.json"
        sha = journal.fingerprint(info)
        stats = json.loads(info.read_text())
        case, = [c for c in cases if (c["seed"],c["hidden"],c["wiring"])==(meta["seed"],*pair)]
        source = folder/"base.nvm"
        initial = journal.fingerprint(source)
        require(sha==case["source"] and (stats["seed"],stats["hidden"],stats["wiring"])==
                (meta["seed"],*pair) and stats["binary"]==meta["binary"] and
                initial==stats["initial"],"different E14 source")
        if pair==GUEST:
            require(initial==meta["checkpoints"]["base"]==journal.fingerprint(root/name/"base.nvm"),
                    "physical calibration differs from E14")
        result[pair] = source,initial,sha
    return result


def inputs(lab,name,work):
    root,old = lab/"15",lab/"14"
    folder = root/name
    binary = old/"echo-span"
    meta = json.loads((folder/"meta.json").read_text())
    seed = meta["seed"]
    report = json.loads((old/f"audit-{seed}.json").read_text())
    require(name==f'{seed}-{meta["layout"]}' and meta["fork"] is True and
            (meta["hidden"],meta["wiring"])==GUEST and meta["binary"]==report["binary"]==journal.fingerprint(binary)
            and meta["reference_journal"]==report["journal"]==journal.fingerprint(old/name/"journal.jsonl")
            and (report["seed"],report["layout"])==(seed,meta["layout"])
            and meta["checkpoints"]["base"]==report["checkpoints"]["base"]["sha256"]==
            journal.fingerprint(folder/"base.nvm"),"unmatched E15 source")
    texts,info = prefix(folder,seed,fork.references(lab,meta))
    audit = root/f"audit-{seed}.json"
    if audit.exists():
        verified = json.loads(audit.read_text())
        require(verified["binary"]==meta["binary"] and verified["pixels"]["displays"]==texts and
                info["stable"]==meta["hashes"]["stable.jsonl"] and
                verified["journal"]==meta["hashes"]["journal.jsonl"]==journal.fingerprint(folder/"journal.jsonl"),
                "different final E15 recording")
    work.mkdir(parents=True,exist_ok=True)
    files = {}
    for i,screen in enumerate(DISPLAYS):
        key = texts[screen]
        path = work/f"{i}.ppm"
        source = folder if not screen or screen in fork.DISPLAYS else old/name
        journal.restore_frame(source,key,path)
        files[key] = path
    templates = {c:texts[c or ""] for c in (None,"a","d")}
    require(templates[None]==meta["blank"] and all(templates[v]==k for k,v in meta["templates"].items()),
            "wrong physical effects")
    effects = {k:visual_change(files[templates[None]],files[v])["sensors"] for k,v in templates.items()}
    rec = SimpleNamespace(seed=seed,layout=meta["layout"],binary=binary,table="ad" if seed==7811 else "da",
                          files=files,templates=templates,effects=effects,parents=parents(lab,name,meta),**info)
    return rec,texts


def scores(replies):
    require(set(replies)==set(fork.DISPLAYS) and all(v in ("a","d",None) for v in replies.values()),
            "incomplete E15 responses")
    totals = {k:sum(replies[c]==fork.expected(c) for c in cues) for k,cues in GROUPS.items()}
    return dict(replies=replies,silent=sum(v is None for v in replies.values()),**totals)


def probe(rec,texts,source,run,offset):
    records = []
    with run(rec.binary,source,"blind") as (decide,observe,_):
        for j,cue in enumerate(fork.probes(rec.seed)):
            sent,net = Replay.step(rec,decide,observe,[texts[s] for s in ("","",cue,cue)])
            revision_score.clock(net,offset+j)
            require(all(net[k]==0 for k in FROZEN) and net["consequence"]==rec.effects[sent],
                    "learning or unexpected blind effect")
            records.append(dict(cue=cue,sent=sent,net=net))
    return scores({r["cue"]:r["sent"] for r in records}),records


def lesson(rec,texts,source,target,run,arm,count,offset,partner):
    history = []
    visible = {v:k for k,v in rec.templates.items()}
    with run(rec.binary,source,"lesson",target,lag=fork.LAGS[arm]) as (decide,observe,_):
        def perform(j,cue,example=None,feedback=None):
            require(j==len(history) and cue in fork.TRAIN and example in (None,"a","d")
                    and feedback is None,"unexpected teaching cue")
            screens = [texts[s] for s in ("","",cue,cue+(example or ""))]
            sent,net = Replay.step(rec,decide,observe,screens)
            revision_score.clock(net,offset+j)
            require(net["consequence"]==rec.effects[sent],"different action effect")
            history.append(dict(cue=cue,example=example,sent=sent,net=net))
            return visible[rec.templates[sent]]
        partner.practice(arm,count,perform)
    require(len(history)==count,"wrong lesson duration")
    return history


def remember(partner,arm,count,history):
    """Restore the external partner from past exercise answers alone, without any test data."""
    require(len(history)==count,"incomplete training history")
    def perform(j,cue,example=None,feedback=None):
        row = history[j]
        require((cue,example,feedback)==(row["cue"],row["example"],None),"changed past instruction")
        return row["sent"]
    partner.practice(arm,count,perform)


def install(work,folder):
    """A crash between installing files and saving progress may leave an unindexed prefix."""
    for item in work.iterdir():
        target = folder/item.name
        if target.exists():
            require(journal.fingerprint(target)==journal.fingerprint(item),"conflicting partial result")
        else:
            item.rename(target)


def branch(rec,texts,source,run,arm,count,offset,partner,work):
    target = work/f"{arm}.nvm"
    if arm=="F":
        history = contrast_score.free(rec,source,target,run,count,offset)
    else:
        history = lesson(rec,texts,source,target,run,arm,count,offset,partner)
    end = offset+count
    state = journal.fingerprint(target)
    immediate,blind = probe(rec,texts,target,run,end)
    data = dict(history=history,blind=blind)
    stats = dict(state=state,examples=sum(r.get("example") is not None for r in history),tests={"0":immediate})
    if arm in fork.DELAY:
        last = work/f"{arm}-60.nvm"
        data["free"] = contrast_score.free(rec,target,last,run,60,end)
        stats["late"] = journal.fingerprint(last)
        stats["tests"]["60"],data["delayed"] = probe(rec,texts,last,run,end+60)
        require(stats["late"]==journal.fingerprint(last),"delayed test changed its source")
    require(state==journal.fingerprint(target),"changed immediate state")
    path = work/f"{arm}.json.gz"
    journal.store(path,data)
    stats["trace"] = journal.fingerprint(path)
    return stats,data


def check_probe(rec,rows,expected,offset):
    require([r["cue"] for r in rows]==fork.probes(rec.seed) and
            scores({r["cue"]:r["sent"] for r in rows})==expected,"changed probe results")
    for j,r in enumerate(rows):
        revision_score.clock(r["net"],offset+j)
        require(all(r["net"][k]==0 for k in FROZEN),"changed frozen probe")


def restored(folder,rec,arm,count,offset,stats,partner):
    require(stats["state"]==journal.fingerprint(folder/f"{arm}.nvm"),"changed saved state")
    data = marker_compare.load(folder/f"{arm}.json.gz",stats["trace"])
    extra = arm in fork.DELAY
    require(set(data)==({"history","blind","free","delayed"} if extra else {"history","blind"})
            and set(stats["tests"])==({"0","60"} if extra else {"0"})
            and len(data["history"])==count and
            stats["examples"]==sum(r.get("example") is not None for r in data["history"]),"invalid branch")
    for j,row in enumerate(data["history"]):
        revision_score.clock(row["net"],offset+j)
    if arm!="F":
        remember(partner,arm,count,data["history"])
    check_probe(rec,data["blind"],stats["tests"]["0"],offset+count)
    if extra:
        require(stats["late"]==journal.fingerprint(folder/f"{arm}-60.nvm")
                and len(data["free"])==60,"changed delayed state")
        for j,row in enumerate(data["free"]):
            revision_score.clock(row["net"],offset+count+j)
        check_probe(rec,data["delayed"],stats["tests"]["60"],offset+count+60)
    return data


def series(rec,texts,pair,folder):
    folder.mkdir(parents=True,exist_ok=True)
    source,initial,sha = rec.parents[pair]
    header = dict(seed=rec.seed,layout=rec.layout,hidden=pair[0],wiring=pair[1],
                  binary=journal.fingerprint(rec.binary),journal=rec.journal,stable=rec.stable,
                  screens=texts,initial=initial,source=sha)
    require(initial==journal.fingerprint(source) and sha==journal.fingerprint(source.parent/"results.json"),
            "changed E14 input")
    run = partial(process,field=pair)
    progress,final = folder/"progress.json",folder/"results.json"
    require(not (progress.exists() and final.exists()),"conflicting progress records")
    if final.exists() or progress.exists():
        report = json.loads((final if final.exists() else progress).read_text())
        done = tuple(report["branches"])
        require(all(report[k]==v for k,v in header.items()) and done==fork.ARMS[:len(done)]
                and (not final.exists() or done==fork.ARMS),"changed run identity or branch order")
        base = marker_compare.load(folder/"Z.json.gz",report["trace"])
        check_probe(rec,base,report["baseline"],32)
    else:
        baseline,base = probe(rec,texts,source,run,32)
        with TemporaryDirectory(dir=folder,prefix=".Z-") as temp:
            journal.store(Path(temp)/"Z.json.gz",base)
            install(Path(temp),folder)
        report = dict(header,baseline=baseline,trace=journal.fingerprint(folder/"Z.json.gz"),branches={})
        journal.store(progress,report)
    if pair==GUEST:
        require(span_score.digest(base)==rec.blind,"different baseline in recorded population")
    del base
    partner = fork.Partner()
    states = {"base":(source,initial,32)}
    background = None
    for arm,_,phase,count,parent,child in fork.units():
        if phase=="blind":
            continue
        path,prior,offset = states[parent]
        require(child==arm and phase==("free" if arm=="F" else "lesson") and
                prior==journal.fingerprint(path),"different branch parent")
        existing = arm in report["branches"]
        if existing:
            stats = report["branches"][arm]
            data = restored(folder,rec,arm,count,offset,stats,partner)
        else:
            with TemporaryDirectory(dir=folder,prefix=f".{arm}-") as temp:
                stats,data = branch(rec,texts,path,run,arm,count,offset,partner,Path(temp))
                install(Path(temp),folder)
        require(prior==journal.fingerprint(path),"altered parent")
        if arm in fork.DELAY:
            noise = relative_arrivals(data["free"])
            require(background is None or noise==background,"different free background")
            background = noise
        if arm=="F":
            require(relative_arrivals(data["history"])==background[:count],"different free control")
        states[arm] = folder/f"{arm}.nvm",stats["state"],offset+count
        if not existing:
            report["branches"][arm] = stats
            journal.store(progress,report)
        del data
    require(tuple(report["branches"])==fork.ARMS and initial==journal.fingerprint(source)
            and header["binary"]==journal.fingerprint(rec.binary),"incomplete or changed run")
    if not final.exists():
        progress.rename(final)
    return report["baseline"]["fresh"],[report["branches"][a]["tests"]["0"]["fresh"] for a in fork.ARMS]


def run(lab,dest,jobs):
    require(1<=jobs<=6,"invalid parallelism")
    cache = Path("/dev/shm")
    with TemporaryDirectory(dir=cache if cache.is_dir() else None) as temp:
        data = {n:inputs(lab,n,Path(temp)/n) for n in mixed_score.NAMES}
        require(len({tuple(sorted(v[1].items())) for v in data.values()})==1,"different full guest images")
        pairs = sorted(PAIRS,key=lambda p:(p!=GUEST,-p[0],p[1]))
        futures = {}
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            for pair in pairs:
                for name in mixed_score.NAMES:
                    folder = dest/name/label(*pair)
                    futures[pool.submit(series,*data[name],pair,folder)] = folder
            for job in as_completed(futures):
                folder = futures[job]
                print(folder.parent.name,folder.name,*job.result(),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=6)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
