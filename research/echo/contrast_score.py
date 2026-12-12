"""E11. Frozen probes and continued learning from E10 V64 on independently archived guest RGB."""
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
from . import contrast, marker_compare, mixed_score, revision, revision_score, stop, stop_birth
from .audit import require
from .command_audit import visual_change
from .lesson import process
from .lesson_score import Replay
from .spacing_score import relative_arrivals
from .transfer_audit import FROZEN, WINDOW, archive

ARMS = (*contrast.ARMS,"R","P")
PREFIX = (("B","blind",72),("A","lesson",56),("A","blind",72),("D","lesson",56))


def prefix(folder,seed,known):
    """Pin only the complete rows through the last D lesson. Later appends are irrelevant."""
    digest = sha256()
    texts = {s:known[s] for s in ("",*revision.DISPLAYS)}
    stable = (folder/"stable.jsonl").read_bytes()
    samples = list(map(json.loads,stable.splitlines()))
    require(len(samples)==44,"missing stable exposure evidence")
    seen = 0
    index = 0
    with (folder/"journal.jsonl").open("rb") as stream:
        for arm,phase,count in PREFIX:
            for j in range(count):
                line = stream.readline()
                require(line.endswith(b"\n"),"incomplete E11 journal prefix")
                digest.update(line)
                row = json.loads(line)
                require((row["i"],row["j"],row["arm"],row["phase"])==(index,j,arm,phase)
                        and row["feedback"] is None,"different source sequence")
                index += 1
                cue = row["cue"]
                if phase=="blind":
                    require(cue==contrast.probes(seed)[j] and row["example"] is None
                            and all(row["net"][k]==0 for k in FROZEN),"changed probe")
                else:
                    block,slot = divmod(j,contrast.BLOCK)
                    require(cue==contrast.TRAIN[block],"different demonstration source")
                    if not slot:
                        show = arm=="D" or row["sent"]!=contrast.expected(cue)
                    demo = contrast.expected(cue) if show and 0<slot<6 else None
                    require(row["example"]==demo,"changed demonstration")
                pair = cue+(row["example"] or "")
                require(row["before"]==row["after"]==texts[""] and row["sent"] in (None,"a","d")
                        and row["answer"]==texts[row["sent"] or ""],"different baseline or answer")
                for label,key in ((cue,"stimulus"),(pair,"demonstration")):
                    if label not in texts:
                        evidence = samples[seen]
                        seen += 1
                        series = evidence["samples"]
                        before,after = (("t","shown") if key=="stimulus" else ("shown","shown_demo"))
                        require(evidence["cue"]==label and len(series)==3 and
                                all(k==row[key] for t,k in series) and
                                row[before]<series[0][0]<series[1][0]<series[2][0]==row[after],
                                "unstable frame or different source time")
                    require(texts.setdefault(label,row[key])==row[key],"changed full screen")
    expected = {"",*contrast.DISPLAYS,*(c+contrast.expected(c) for c in contrast.TRAIN)}
    require(seen==44 and set(texts)==expected and len(set(texts.values()))==81,"ambiguous or missing screen")
    return texts,digest.hexdigest(),sha256(stable).hexdigest()


def parents(lab,name,meta):
    root = lab/"10"
    comparison = json.loads((root/"comparison.json").read_text())
    result = {}
    for pair in stop_birth.PAIRS:
        folder = root/"scale"/name/stop_birth.label(*pair)
        info = folder/"results.json"
        sha = journal.fingerprint(info)
        stats = json.loads(info.read_text())
        case, = [c for c in comparison["cases"] if
                 (c["seed"],c["hidden"],c["wiring"])==(meta["seed"],*pair)]
        require(sha==case["source"] and (stats["seed"],stats["hidden"],stats["wiring"])==
                (meta["seed"],*pair) and stats["binary"]==meta["binary"],"different E10 source")
        trace = marker_compare.load(folder/"V.json.gz",stats["branches"]["V"]["trace"])
        path = folder/"V-64.nvm"
        digest = journal.fingerprint(path)
        require(trace[1]["step"]==64 and trace[1]["sha256"]==digest
                and trace[1]["free"][-1]["net"]["end"]==200*WINDOW,"wrong E10 checkpoint")
        if pair==stop_birth.GUEST:
            require(digest==meta["checkpoints"]["V64"]==journal.fingerprint(root/name/"V64.nvm"),
                    "physical V64 differs from archived replay")
        result[pair] = path,digest,sha
    return result


def inputs(lab,name,work):
    binary = lab/"09/echo-stop"
    folder = lab/"11"/name
    old,_ = archive(lab/"10"/name,journal.fingerprint(binary))
    meta = json.loads((folder/"meta.json").read_text())
    seed = old["seed"]
    report = json.loads((lab/"10"/f"audit-{seed}.json").read_text())
    require(meta["contrast"] is True and name==f'{seed}-{old["layout"]}' and all(meta[k]==old[k]
            for k in ("iso","seed","layout","hidden","wiring","blank","templates","binary"))
            and meta["checkpoints"]["V64"]==old["checkpoints"]["V64"]==journal.fingerprint(folder/"V64.nvm")
            and meta["parent_journal"]==old["hashes"]["journal.jsonl"]==report["journal"],
            "unmatched E10 guest")
    texts,sha,stable = prefix(folder,seed,contrast.references(lab,meta))
    work.mkdir(parents=True,exist_ok=True)
    files = {}
    for i,digest in enumerate(texts.values()):
        path = work/f"{i}.ppm"
        journal.restore_frame(folder,digest,path)
        files[digest] = path
    templates = {c:texts[c or ""] for c in (None,"a","d")}
    require(templates[None]==meta["blank"] and all(templates[v]==k for k,v in meta["templates"].items()),
            "wrong physical effects")
    effects = {k:visual_change(files[templates[None]],files[v])["sensors"] for k,v in templates.items()}
    rec = SimpleNamespace(seed=seed,binary=binary,table="ad" if seed==7811 else "da",prefix=sha,stable=stable,
                          files=files,templates=templates,effects=effects)
    return rec,texts,parents(lab,name,old)


def scores(replies):
    require(set(replies)==set(contrast.DISPLAYS) and all(v in ("a","d",None) for v in replies.values()),
            "incomplete E11 responses")
    def hits(cues):
        return sum(replies[c]==contrast.expected(c) for c in cues)
    return dict(replies=replies,silent=sum(v is None for v in replies.values()),identity=hits("ad"),
                trained=hits(revision_score.TRAINED),new=hits(stop.NEW+stop.MIXED),
                practice=hits(contrast.TRAIN),fresh=hits(contrast.FRESH))


def probe(rec,texts,source,run,offset):
    records = []
    with run(rec.binary,source,"blind") as (decide,observe,_):
        for j,cue in enumerate(contrast.probes(rec.seed)):
            sent,net = Replay.step(rec,decide,observe,[texts[s] for s in ("","",cue,cue)])
            revision_score.clock(net,offset+j)
            require(all(net[k]==0 for k in FROZEN) and net["consequence"]==rec.effects[sent],
                    "learning or unexpected blind effect")
            records.append(dict(cue=cue,sent=sent,net=net))
    return scores({r["cue"]:r["sent"] for r in records}),records


def baseline(rec,texts,pair,parent,folder):
    source,initial,sha = parent
    stats,rows = probe(rec,texts,source,partial(process,field=pair),200)
    require(initial==journal.fingerprint(source),"changed baseline")
    path = folder/"B.json.gz"
    journal.store(path,rows)
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],binary=journal.fingerprint(rec.binary),
                source=sha,initial=initial,screens=texts,prefix=rec.prefix,stable=rec.stable,baseline=stats,
                trace=journal.fingerprint(path))


def lessons(rec,texts,source,target,run,arm,rotated):
    history = []
    visible = {v:k for k,v in rec.templates.items()}
    with run(rec.binary,source,"lesson",target) as (decide,observe,_):
        def perform(j,cue,example=None):
            require(j==len(history) and cue in contrast.TRAIN,"unexpected teaching cue")
            screens = [texts[s] for s in ("","",cue,cue+(example or ""))]
            sent,net = Replay.step(rec,decide,observe,screens)
            revision_score.clock(net,200+j)
            require(net["consequence"]==rec.effects[sent],"different action effect")
            history.append(dict(cue=cue,example=example,sent=sent,net=net))
            return visible[rec.templates[sent]]
        mask = contrast.practice(arm,contrast.BUDGET,perform,rotated=rotated)
    require(len(history)==56 and len(mask)==8 and all(type(b) is bool for b in mask)
            and all((r["example"] is not None)==(mask[j//7] and 0<j%7<6)
                    for j,r in enumerate(history)),"different lesson dose")
    return history,mask


def free(rec,source,target,run,count,offset):
    rows = mixed_score.free(rec,source,target,count,run=run)
    for j,r in enumerate(rows):
        revision_score.clock(r["net"],offset+j)
        require(r["net"]["consequence"]==rec.effects[r["sent"]],"different spontaneous effect")
    return rows


def check_continuation(source,rows):
    """F continues the archived V trajectory, interrupted only by frozen leaf probes."""
    folder = source.parent
    info = json.loads((folder/"results.json").read_text())
    trace = marker_compare.load(folder/"V.json.gz",info["branches"]["V"]["trace"])
    expected = trace[2]["free"][:120]
    require(len(expected)==len(rows)==120 and all(r=={k:old[k] for k in ("sent","noise","net")}
            for r,old in zip(rows,expected,strict=True)),"E10 V continuation changed")


def branch(rec,texts,pair,parent,folder,arm,rotated=None):
    run = partial(process,field=pair)
    source,initial,_ = parent
    target = folder/f"{arm}.nvm"
    if arm=="F":
        history,mask = free(rec,source,target,run,56,200),()
    else:
        history,mask = lessons(rec,texts,source,target,run,arm,rotated)
    require(initial==journal.fingerprint(source),"changed parent")
    digest = journal.fingerprint(target)
    immediate,blind = probe(rec,texts,target,run,256)
    last = folder/f"{arm}-64.nvm"
    actions = free(rec,target,last,run,64,256)
    later = journal.fingerprint(last)
    after,delayed = probe(rec,texts,last,run,320)
    require(digest==journal.fingerprint(target) and later==journal.fingerprint(last),"changed checkpoint")
    if arm=="F":
        check_continuation(source,history+actions)
    path = folder/f"{arm}.json.gz"
    journal.store(path,dict(history=history,blind=blind,free=actions,delayed=delayed))
    return dict(trace=journal.fingerprint(path),state=digest,late=later,mask=mask,examples=5*sum(mask),
                tests={"0":immediate,"64":after}),relative_arrivals((history+actions)[:64] if arm=="F" else actions)


def rotate(mask,distance):
    require(len(mask)==8 and all(type(b) is bool for b in mask) and distance in (1,2),"invalid mask")
    rotated = mask[-distance:]+mask[:-distance]
    if distance==2:
        require(sum(rotated[::2])==sum(mask[::2]),"different single-character dose")
    return rotated


def task(rec,texts,pair,parent,folder,arm):
    if arm=="B":
        return baseline(rec,texts,pair,parent,folder)
    stats,noise = branch(rec,texts,pair,parent,folder,arm)
    results = {arm:stats}
    if arm=="A":
        for key,distance in (("R",1),("P",2)):
            mask = rotate(stats["mask"],distance)
            control,background = branch(rec,texts,pair,parent,folder,key,mask)
            require(control["mask"]==mask and control["examples"]==stats["examples"]
                    and background==noise,"unmatched dose or noise")
            if mask==stats["mask"]:
                require(control==stats,"identical demonstration schedule did not replicate A")
            results[key] = control
    return results,noise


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
                    for arm in ("B",*contrast.ARMS):
                        job = pool.submit(task,rec,texts,pair,parents[pair],folder,arm)
                        jobs_by_arm[job] = folder,arm
            for job in as_completed(jobs_by_arm):
                folder,arm = jobs_by_arm[job]
                report,arms,noise = reports[folder]
                if arm=="B":
                    report.update(job.result())
                else:
                    new,background = job.result()
                    arms.update(new)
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
