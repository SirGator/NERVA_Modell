"""E12. Replay interleaved teaching with the original E11 blocks and free controls."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast, contrast_score as prior, marker_compare, mixed_score, revision_score, stop_birth, weave
from .audit import require
from .lesson import process
from .lesson_score import Replay
from .spacing_score import relative_arrivals
from .transfer_audit import FROZEN, archive

ARMS = (*weave.ARMS,"A","F","N")
COMMON = frozenset(weave.DISPLAYS).intersection(contrast.DISPLAYS)


def prefix(folder,seed,known):
    """Check all exposures before reading any of the teacher arms. Ignore subsequent appends."""
    shared = [s for s in weave.DISPLAYS if s in COMMON]
    texts = {s:known[s] for s in ("",*shared,*(c+contrast.target(c) for c in weave.TRAIN))}
    raw = (folder/"stable.jsonl").read_bytes()
    samples = list(map(json.loads,raw.splitlines()))
    require(len(COMMON)==44 and len(samples)==28,"missing registered screens or stable reads")
    digest = sha256()
    seen = 0
    with (folder/"journal.jsonl").open("rb") as stream:
        for i,cue in enumerate(weave.probes(seed)):
            line = stream.readline()
            require(line.endswith(b"\n"),"incomplete baseline")
            digest.update(line)
            row = json.loads(line)
            require((row["i"],row["j"],row["arm"],row["phase"],row["cue"])==(i,i,"B","blind",cue)
                    and row["example"] is None and row["feedback"] is None
                    and all(row["net"][k]==0 for k in FROZEN),"wrong baseline or external help")
            key = row["stimulus"]
            require(row["before"]==row["after"]==texts[""] and key==row["demonstration"]
                    and row["sent"] in (None,"a","d") and row["answer"]==texts[row["sent"] or ""],
                    "different input line, prompt or effect")
            if cue in weave.NEW:
                item = samples[seen]
                seen += 1
                series = item["samples"]
                require(item["cue"]==cue and len(series)==3 and all(k==key for _,k in series)
                        and row["t"]<series[0][0]<series[1][0]<series[2][0]==row["shown"]
                        and key not in known.values(),"unstable or already known screen")
            require(texts.setdefault(cue,key)==key,"different shared screen")
    require(seen==28 and len(texts)==len(set(texts.values()))==81,"ambiguous or missing E12 images")
    return texts,digest.hexdigest(),sha256(raw).hexdigest()


def inputs(lab,name,work):
    rec,known,parents = prior.inputs(lab,name,work/"contrast")
    folder = lab/"12"/name
    old,_ = archive(lab/"11"/name,journal.fingerprint(rec.binary))
    meta = json.loads((folder/"meta.json").read_text())
    require(meta["weave"] is True and meta["reference_journal"]==old["hashes"]["journal.jsonl"]
            and all(meta[k]==old[k] for k in ("iso","seed","layout","hidden","wiring","blank",
                                              "templates","binary","parent_journal"))
            and meta["checkpoints"]["V64"]==old["checkpoints"]["V64"]==journal.fingerprint(folder/"V64.nvm")
            and weave.references(lab,meta)==known,"different E11 references or source checkpoint")
    texts,rec.prefix,rec.stable = prefix(folder,rec.seed,known)
    # The eight teacher images are already verified in E11. Check all 73
    # individual baseline frames in E12 itself, even if a hash is familiar.
    for i,cue in enumerate(("",*weave.DISPLAYS)):
        key = texts[cue]
        rec.files[key] = work/f"{i}.ppm"
        journal.restore_frame(folder,key,rec.files[key])
    rec.files = {v:rec.files[v] for v in texts.values()}
    rec.reference = lab/"11/scale"/name
    cases = json.loads((lab/"11/comparison.json").read_text())["cases"]
    rec.controls = {}
    for pair,(_,initial,source) in parents.items():
        path = rec.reference/stop_birth.label(*pair)/"results.json"
        case, = [c for c in cases if (c["seed"],c["hidden"],c["wiring"])==(rec.seed,*pair)]
        old = json.loads(path.read_text())
        require(case["source"]==journal.fingerprint(path) and old["initial"]==initial and
                old["source"]==source and old["screens"]==known,"changed E11 reference")
        rec.controls[pair] = case["source"]
    return rec,texts,parents


def scores(replies):
    require(set(replies)==set(weave.DISPLAYS) and all(v in ("a","d",None) for v in replies.values()),
            "incomplete E12 responses")
    def hits(cues):
        return sum(replies[c]==weave.expected(c) for c in cues)
    return dict(replies=replies,silent=sum(v is None for v in replies.values()),identity=hits("ad"),
                trained=hits(revision_score.TRAINED),new=hits(weave.NEW),
                practice=hits(weave.TRAIN),fresh=hits(weave.FRESH))


def probe(rec,texts,source,run,offset):
    records = []
    with run(rec.binary,source,"blind") as (decide,observe,_):
        for j,cue in enumerate(weave.probes(rec.seed)):
            sent,net = Replay.step(rec,decide,observe,[texts[s] for s in ("","",cue,cue)])
            revision_score.clock(net,offset+j)
            require(all(net[k]==0 for k in FROZEN) and net["consequence"]==rec.effects[sent],
                    "learning or unexpected blind effect")
            records.append(dict(cue=cue,sent=sent,net=net))
    return scores({r["cue"]:r["sent"] for r in records}),records


def compare_probe(old,rows):
    """Match by visible cue. Only the very first slot can receive residual free current."""
    def index(records):
        require(len(records)==72 and len({r["cue"] for r in records})==72,"incomplete control")
        return {r["cue"]:(j,r) for j,r in enumerate(records)}
    previous,now = index(old),index(rows)
    require(previous.keys() & now.keys()==COMMON,"wrong common probes")
    for cue in COMMON:
        i,a = previous[cue]
        j,b = now[cue]
        require(a["sent"]==b["sent"] and all(a["net"][k]==b["net"][k] for k in
                ("choice","views","active","consequence")),"different response on a common probe")
        if i and j:
            require(a["net"]["drive"]==b["net"]["drive"],"different common motor readout")


def verify_control(rec,pair,arm,data,stats):
    folder = rec.reference/stop_birth.label(*pair)
    path = folder/"results.json"
    require(journal.fingerprint(path)==rec.controls[pair],"modified comparison source")
    previous = json.loads(path.read_text())
    if arm=="B":
        compare_probe(marker_compare.load(folder/"B.json.gz",previous["trace"]),data)
        return
    control = previous["branches"][arm]
    for name,file in (("state",f"{arm}.nvm"),("late",f"{arm}-64.nvm")):
        require(control[name]==stats[name]==journal.fingerprint(folder/file),"different control state")
    old = marker_compare.load(folder/f"{arm}.json.gz",control["trace"])
    require(list(stats["mask"])==control["mask"] and stats["examples"]==control["examples"]
            and data["history"]==old["history"] and data["free"]==old["free"],"different control trajectory")
    for name in ("blind","delayed"):
        compare_probe(old[name],data[name])


def lessons(rec,texts,source,target,run,arm):
    history = []
    visible = {v:k for k,v in rec.templates.items()}
    with run(rec.binary,source,"lesson",target) as (decide,observe,_):
        def perform(j,cue,example=None):
            require(j==len(history) and cue in weave.TRAIN,"unexpected teaching cue")
            screens = [texts[s] for s in ("","",cue,cue+(example or ""))]
            sent,net = Replay.step(rec,decide,observe,screens)
            revision_score.clock(net,200+j)
            require(net["consequence"]==rec.effects[sent],"different action effect")
            history.append(dict(cue=cue,example=example,sent=sent,net=net))
            return visible[rec.templates[sent]]
        mask = weave.practice(arm,weave.BUDGET,perform)
    require(len(history)==56 and len(mask)==8 and all(type(b) is bool for b in mask),"wrong teaching dose")
    for cue,show in zip(weave.TRAIN,mask,strict=True):
        expected = contrast.target(cue) if show else None
        require([r["example"] for r in history if r["cue"]==cue]==[None]+[expected]*5+[None],
                "mask and actual examples differ in TRAIN order")
    return history,mask


def task(rec,texts,pair,parent,folder,arm):
    run = partial(process,field=pair)
    source,initial,sha = parent
    path = folder/f"{arm}.json.gz"
    if arm=="B":
        baseline,rows = probe(rec,texts,source,run,200)
        require(initial==journal.fingerprint(source),"changed baseline")
        verify_control(rec,pair,arm,rows,None)
        journal.store(path,rows)
        return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],binary=journal.fingerprint(rec.binary),
                    source=sha,control=rec.controls[pair],initial=initial,screens=texts,prefix=rec.prefix,
                    stable=rec.stable,baseline=baseline,trace=journal.fingerprint(path))
    target = folder/f"{arm}.nvm"
    if arm=="F":
        history,mask = prior.free(rec,source,target,run,56,200),()
    else:
        history,mask = lessons(rec,texts,source,target,run,arm)
    require(initial==journal.fingerprint(source),"changed parent")
    digest = journal.fingerprint(target)
    immediate,blind = probe(rec,texts,target,run,256)
    last = folder/f"{arm}-64.nvm"
    actions = prior.free(rec,target,last,run,64,256)
    later = journal.fingerprint(last)
    after,delayed = probe(rec,texts,last,run,320)
    require(digest==journal.fingerprint(target) and later==journal.fingerprint(last),"changed checkpoint")
    data = dict(history=history,blind=blind,free=actions,delayed=delayed)
    stats = dict(state=digest,late=later,mask=mask,examples=5*sum(mask),tests={"0":immediate,"64":after})
    if arm in ("A","F"):
        verify_control(rec,pair,arm,data,stats)
    journal.store(path,data)
    stats["trace"] = journal.fingerprint(path)
    first = sha256(journal.compact(history[:8]).encode()).hexdigest()
    return stats,relative_arrivals((history+actions)[:64] if arm=="F" else actions),first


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
                    reports[folder] = {},{},[],{}
                    for arm in ("B",*ARMS):
                        job = pool.submit(task,rec,texts,pair,parents[pair],folder,arm)
                        jobs_by_arm[job] = folder,arm
            for job in as_completed(jobs_by_arm):
                folder,arm = jobs_by_arm[job]
                report,arms,noise,first = reports[folder]
                if arm=="B":
                    report.update(job.result())
                else:
                    stats,background,first[arm] = job.result()
                    arms[arm] = stats
                    noise.append(background)
                if report and len(arms)==len(ARMS):
                    require(all(b==noise[0] for b in noise),"different free background")
                    require(first["H"]==first["J"]==first["N"] and arms["H"]["mask"]==arms["J"]["mask"],
                            "different initial round or number of examples per exercise")
                    report["branches"] = {a:arms[a] for a in ARMS}
                    journal.store(folder/"results.json",report)
                    print(folder.parent.name,folder.name,report["baseline"]["new"],
                          [(arms[a]["examples"],arms[a]["tests"]["0"]["new"]) for a in ARMS],flush=True)
    require(binary==journal.fingerprint(lab/"09/echo-stop"),"changed binary")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=6)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
