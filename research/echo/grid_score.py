"""E13. Replay three-column demonstrations and visible markers on archived V64 graphs."""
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
from . import contrast_score as prior, grid, marker_score, mixed_score, revision_score, stop_birth
from .audit import require
from .command_audit import visual_change
from .lesson import process
from .lesson_score import Replay
from .spacing_score import relative_arrivals
from .transfer_audit import FROZEN, archive

ARMS = grid.ARMS+grid.CONTROLS
PREFIX = (("B","blind",72),("D","lesson",60),("D","blind",72),
          ("C","lesson",60),("C","blind",72),("I","lesson",60))


def marker(feedback):
    if feedback is None:
        return ""
    require(isinstance(feedback,dict) and feedback.get("text") in ("p","q")
            and feedback==dict(source="environment",selection="rule",model=None,
                               kind="marker",text=feedback["text"]),"unregistered marker")
    return feedback["text"]


def prefix(folder,seed,known):
    """Pin 396 complete rows and the matching stable reads only. Later markers may be appended."""
    texts = dict(known)
    require(set(texts)=={"",*grid.DISPLAYS[:8],*grid.NEW} and len(texts)==37,"wrong E12 images")
    digest,stable = sha256(),sha256()
    view = grid.probes(seed)
    index = 0
    with (folder/"journal.jsonl").open("rb") as stream, (folder/"stable.jsonl").open("rb") as samples:
        for arm,phase,count in PREFIX:
            for j in range(count):
                line = stream.readline()
                require(line.endswith(b"\n"),"incomplete E13 journal prefix")
                digest.update(line)
                row = json.loads(line)
                require((row["i"],row["j"],row["arm"],row["phase"])==(index,j,arm,phase),
                        "different source sequence")
                cue,example = row["cue"],row["example"]
                tag = marker(row["feedback"])
                if phase=="blind":
                    require(cue==view[j] and example is None and not tag and
                            all(row["net"][k]==0 for k in FROZEN),"changed probe")
                else:
                    assisted = j%5 in (1,3)
                    require(cue==grid.TRAIN[j//5] and bool(tag)==(arm=="I" and assisted)
                            and (example is None or assisted and arm in ("C","D")
                                 and example==grid.expected(cue))
                            and (arm!="D" or (example is not None)==assisted),
                            "unexpected lesson exposure")
                require(row["before"]==texts[""] and row["sent"] in (None,"a","d") and
                        row["answer"]==texts[row["sent"] or ""] and
                        row["reply_to"]==(index-1 if tag else None),"changed baseline or response")
                index += 1
                for label,key,a,b in ((tag,"after","t","input_end"),(cue,"stimulus","input_end","shown"),
                                      (cue+(example or ""),"demonstration","shown","shown_demo")):
                    if label not in texts:
                        raw = samples.readline()
                        require(raw.endswith(b"\n"),"missing stable samples")
                        stable.update(raw)
                        evidence = json.loads(raw)
                        series = evidence["samples"]
                        require(evidence["cue"]==label and len(series)==3 and
                                all(k==row[key] for t,k in series) and
                                row[a]<series[0][0]<series[1][0]<series[2][0]==row[b],
                                "unstable frame or different source time")
                    require(texts.setdefault(label,row[key])==row[key],"changed full screen")
    expected = {"",*grid.DISPLAYS,*(c+grid.expected(c) for c in grid.TRAIN)}
    require(index==396 and len(expected)==85 and set(texts)-{"p","q"}==expected and
            len(texts)==len(set(texts.values())),"ambiguous or missing image")
    return texts,digest.hexdigest(),stable.hexdigest()


def marker_sources(lab,name,meta,texts):
    """Match both symbols to E9c, using that guest's original frame only for an unseen marker."""
    folder = lab/"09/marker"/name
    old,rows = archive(folder,journal.fingerprint(lab/"09/echo-field"))
    report = json.loads((folder.parent/f'audit-{meta["seed"]}.json').read_text())
    require(old["marker"] is True and all(old[k]==meta[k] for k in ("iso","seed","layout","blank","templates"))
            and old["hashes"]["journal.jsonl"]==report["journal"] and old["binary"]==report["binary"],
            "different E9c references")
    symbols = marker_score.markers(rows,meta["blank"])
    result = {s:lab/"13"/name for s in texts}
    for key in ("p","q"):
        result.setdefault(key,folder)
        require(texts.setdefault(key,symbols[key])==report["pixels"]["displays"][key]==symbols[key],
                "different marker appearance")
    require(len(texts)==len(set(texts.values()))==87,"ambiguous marker")
    return result


def inputs(lab,name,work):
    binary = lab/"09/echo-stop"
    folder = lab/"13"/name
    old,_ = archive(lab/"12"/name,journal.fingerprint(binary))
    meta = json.loads((folder/"meta.json").read_text())
    seed = old["seed"]
    require(meta["grid"] is True and name==f'{seed}-{old["layout"]}'
            and meta["reference_journal"]==old["hashes"]["journal.jsonl"]
            and all(meta[k]==old[k] for k in ("iso","seed","layout","hidden","wiring","blank",
                                              "templates","binary","parent_journal"))
            and meta["checkpoints"]["V64"]==old["checkpoints"]["V64"]==journal.fingerprint(folder/"V64.nvm"),
            "different E12 recording or V64 checkpoint")
    texts,sha,stable = prefix(folder,seed,grid.references(lab,meta))
    sources = marker_sources(lab,name,meta,texts)
    work.mkdir(parents=True,exist_ok=True)
    files = {}
    for i,(label,digest) in enumerate(texts.items()):
        path = work/f"{i}.ppm"
        journal.restore_frame(sources[label],digest,path)
        files[digest] = path
    templates = {c:texts[c or ""] for c in (None,"a","d")}
    require(templates[None]==meta["blank"] and all(templates[v]==k for k,v in meta["templates"].items()),
            "wrong physical effects")
    effects = {k:visual_change(files[templates[None]],files[v])["sensors"] for k,v in templates.items()}
    rec = SimpleNamespace(seed=seed,binary=binary,table="ad" if seed==7811 else "da",prefix=sha,stable=stable,
                          files=files,templates=templates,effects=effects)
    return rec,texts,prior.parents(lab,name,meta)


def scores(replies):
    require(set(replies)==set(grid.DISPLAYS) and all(v in ("a","d",None) for v in replies.values()),
            "incomplete E13 responses")
    def hits(cues):
        return sum(replies[c]==grid.expected(c) for c in cues)
    return dict(replies=replies,silent=sum(v is None for v in replies.values()),identity=hits("ad"),
                trained=hits(revision_score.TRAINED),new=hits(grid.NEW),
                practice=hits(grid.TRAIN),fresh=hits(grid.FRESH))


def probe(rec,texts,source,run,offset):
    records = []
    with run(rec.binary,source,"blind") as (decide,observe,_):
        for j,cue in enumerate(grid.probes(rec.seed)):
            sent,net = Replay.step(rec,decide,observe,[texts[s] for s in ("","",cue,cue)])
            revision_score.clock(net,offset+j)
            require(all(net[k]==0 for k in FROZEN) and net["consequence"]==rec.effects[sent],
                    "learning or unexpected blind effect")
            records.append(dict(cue=cue,sent=sent,net=net))
    return scores({r["cue"]:r["sent"] for r in records}),records


def lessons(rec,texts,source,target,run,arm):
    history = []
    visible = {v:k for k,v in rec.templates.items()}
    with run(rec.binary,source,"lesson",target) as (decide,observe,_):
        def perform(j,cue,example=None,feedback=None):
            require(j==len(history) and cue in grid.TRAIN and example in (None,"a","d"),
                    "unexpected teaching cue")
            screens = [texts[s] for s in ("",marker(feedback),cue,cue+(example or ""))]
            sent,net = Replay.step(rec,decide,observe,screens)
            revision_score.clock(net,200+j)
            require(net["consequence"]==rec.effects[sent],"different action effect")
            history.append(dict(cue=cue,example=example,feedback=feedback,sent=sent,net=net))
            return visible[rec.templates[sent]]
        grid.practice(arm,grid.BUDGET,perform)
    require(len(history)==60,"different lesson duration")
    return history


def task(rec,texts,pair,parent,folder,arm):
    run = partial(process,field=pair)
    source,initial,sha = parent
    path = folder/f"{arm}.json.gz"
    if arm=="B":
        baseline,rows = probe(rec,texts,source,run,200)
        require(initial==journal.fingerprint(source),"changed baseline")
        journal.store(path,rows)
        return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],binary=journal.fingerprint(rec.binary),
                    source=sha,initial=initial,screens=texts,prefix=rec.prefix,stable=rec.stable,
                    baseline=baseline,trace=journal.fingerprint(path))
    target = folder/f"{arm}.nvm"
    if arm=="F":
        history = prior.free(rec,source,target,run,60,200)
    else:
        history = lessons(rec,texts,source,target,run,arm)
    require(initial==journal.fingerprint(source),"changed parent")
    digest = journal.fingerprint(target)
    immediate,blind = probe(rec,texts,target,run,260)
    last = folder/f"{arm}-60.nvm"
    actions = prior.free(rec,target,last,run,60,260)
    later = journal.fingerprint(last)
    after,delayed = probe(rec,texts,last,run,320)
    require(digest==journal.fingerprint(target) and later==journal.fingerprint(last),"changed checkpoint")
    if arm=="F":
        prior.check_continuation(source,history+actions)
    journal.store(path,dict(history=history,blind=blind,free=actions,delayed=delayed))
    stats = dict(state=digest,late=later,examples=sum(r.get("example") is not None for r in history),
                 tests={"0":immediate,"60":after},trace=journal.fingerprint(path))
    return stats,relative_arrivals(history if arm=="F" else actions)


def run(lab,dest,jobs):
    require(1<=jobs<=8 and not dest.exists(),"invalid job count or existing output")
    binary = journal.fingerprint(lab/"09/echo-stop")
    cache = Path("/dev/shm")
    with TemporaryDirectory(dir=cache if cache.is_dir() else None) as temp:
        data = {n:inputs(lab,n,Path(temp)/n) for n in mixed_score.NAMES}
        require(len({tuple(sorted(v[1].items())) for v in data.values()})==1,"different full guest images")
        dest.mkdir(parents=True)
        pairs = sorted(stop_birth.PAIRS,key=lambda p:(-p[0],p[1]))
        jobs_by_arm,reports = {},{}
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            for pair in pairs:
                for name in mixed_score.NAMES:
                    rec,texts,parents = data[name]
                    folder = dest/name/stop_birth.label(*pair)
                    folder.mkdir(parents=True)
                    reports[folder] = {},{},[]
                    for arm in ("B",*ARMS):
                        job = pool.submit(task,rec,texts,pair,parents[pair],folder,arm)
                        jobs_by_arm[job] = folder,arm
            for job in as_completed(jobs_by_arm):
                folder,arm = jobs_by_arm[job]
                report,arms,noise = reports[folder]
                if arm=="B":
                    report.update(job.result())
                else:
                    stats,background = job.result()
                    arms[arm] = stats
                    noise.append(background)
                if report and len(arms)==len(ARMS):
                    require(all(b==noise[0] for b in noise),"different free background")
                    report["branches"] = {a:arms[a] for a in ARMS}
                    journal.store(folder/"results.json",report)
                    print(folder.parent.name,folder.name,report["baseline"]["fresh"],
                          [(arms[a]["examples"],arms[a]["tests"]["0"]["fresh"]) for a in ARMS],flush=True)
    require(binary==journal.fingerprint(lab/"09/echo-stop"),"changed binary")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=6)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
