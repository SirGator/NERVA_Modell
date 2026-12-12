"""E9d. Re-run the external tutor for each lead. Only the recorded RGB exposures enter Echo."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import delay, field, marker, marker_audit, marker_score, mixed, mixed_score
from .audit import require
from .lesson import process
from .transfer_audit import archive, restore

RUN = partial(process,field=(field.HIDDEN,field.WIRING))


def inputs(lab,name,work):
    work.mkdir()
    rec,_,_ = mixed_score.inputs(lab,name,work)
    rec.binary = lab/"09/echo-delay"
    original = journal.fingerprint(lab/"09/echo-field")
    texts,parents = {},{}
    for block in ("field","marker"):
        folder = lab/"09"/block/name
        meta,rows = archive(folder,original)
        report = json.loads((folder.parent/f"audit-{rec.seed}.json").read_text())
        require(report["journal"]==meta["hashes"]["journal.jsonl"] and report["binary"]==original
                and all(meta[k]==rec.meta[k] for k in ("iso","seed","layout","blank","templates"))
                and (meta["hidden"],meta["wiring"])==(field.HIDDEN,field.WIRING),"wrong E9 archive")
        parents[block] = meta
        for key,digest in report["pixels"]["displays"].items():
            require(texts.setdefault(key,digest)==digest,"ambiguous screen")
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"]) for r in rows]
        rec.files.update(restore(folder,rows+extra,work/block))
    marker_audit.schedule(meta,rows)
    initial = folder/"x0.nvm"
    require(parents["field"]["hashes"]["journal.jsonl"]==meta["parent_journal"]
            and parents["field"]["checkpoints"]["x0"]==meta["checkpoints"]["x0"]==journal.fingerprint(initial)
            and all(texts[k or ""]==v for k,v in rec.templates.items())
            and all(texts[c+(mixed.expected(c) or "")] in rec.files for c in marker.CUES)
            and len(texts)==len(set(texts.values())),"wrong x0 or effect")
    view = [r for r in rows if r["arm"]=="N" and r["phase"]=="blind"]
    return rec,texts,initial,view,meta


def train(rec,texts,initial,lead,arm,dest,work):
    # This map decodes only calibrated physical effects observed in exploration.
    visible = {digest:letter for letter,digest in rec.templates.items()}
    history,trials = [],[]
    source = initial
    def perform(j,cue,example=None,feedback=None):
        nonlocal source
        before = journal.fingerprint(source)
        shown = feedback["text"] if feedback else "blank"
        target = work/f"{j}.nvm" if j<23 else dest/(arm+".nvm")
        outcomes = {}
        for key in marker_score.SYMBOLS if j%3 else ("blank",):
            path = target if key==shown else work/"discard.nvm"
            screen = "" if key=="blank" else key
            displays = [texts[s] for s in ("",screen,cue,cue+(example or ""))]
            with RUN(rec.binary,source,"lesson",path,lead=lead) as (decide,observe,_):
                sent,net = rec.step(decide,observe,displays)
            outcomes[key] = dict(sent=sent,net=net)
            if path!=target:
                path.unlink()
        actual = outcomes[shown]
        expected = mixed.expected(cue)
        if j%3:
            previous = history[-1]["sent"]
            prior = "silent" if previous is None else "right" if previous==expected else "wrong"
            trials.append(dict(arm=arm,i=80*marker.ARMS.index(arm)+j,position=j%3+1,source=before,
                               previous=previous,prior=prior,expected=expected,example=example,
                               shown=shown,outcomes=outcomes))
        require(journal.fingerprint(source)==before,"changed origin")
        history.append(dict(j=j,cue=cue,example=example,feedback=feedback,expected=expected,**actual))
        if j:
            source.unlink()
        source = target
        return visible[rec.templates[actual["sent"]]]
    marker.practice(arm,24,perform)
    return history,trials


def measure(context,lead,arm,dest):
    rec,texts,initial,view,meta = context
    with TemporaryDirectory() as work:
        history,trials = train(rec,texts,initial,lead,arm,dest,Path(work))
    state = dest/(arm+".nvm")
    digest = journal.fingerprint(state)
    if lead==300:
        require(digest==meta["checkpoints"][arm],"300 us did not reproduce E9c")
    tests,records = {},[]
    last = 0
    for end in (0,*mixed_score.INTERVALS):
        entry = dict(step=end)
        if end:
            target = dest/f"{arm}-{end}.nvm"
            entry["free"] = mixed_score.free(rec,state,target,end-last,run=RUN)
            entry["sha256"] = journal.fingerprint(target)
            state = target
        tests[str(end)],entry["blind"] = mixed_score.probe(rec,state,view,run=RUN)
        records.append(entry)
        last = end
    raw = dest/(arm+".json.gz")
    journal.store(raw,dict(history=history,trials=trials,retention=records))
    positions = {str(p):marker_score.compare([r for r in trials if r["position"]==p]) for p in (2,3)}
    return dict(tests=tests,positions=positions,state=digest,trace=journal.fingerprint(raw),
                unaided=sum(r["sent"]==r["expected"] for r in history[::3]),
                demonstrated=sum(r["sent"]==r["example"] for r in history if r["example"] is not None))


def run(lab,dest,jobs):
    require(1<=jobs<=16,"invalid parallelism")
    dest.mkdir(parents=True)
    binary = journal.fingerprint(lab/"09/echo-delay")
    with TemporaryDirectory() as temp:
        data = {n:inputs(lab,n,Path(temp)/n) for n in mixed_score.NAMES}
        cases = [(n,t) for t in delay.LEADS for n in mixed_score.NAMES]
        for name,lead in cases:
            (dest/name/str(lead)).mkdir(parents=True)
        def execute(key):
            name,lead,arm = key
            return measure(data[name],lead,arm,dest/name/str(lead))
        queries = [(n,t,a) for n,t in cases for a in marker.ARMS]
        results = {}
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            for (name,lead,arm),stats in zip(queries,pool.map(execute,queries),strict=True):
                branches = results.setdefault((name,lead),{})
                branches[arm] = stats
                if len(branches)==len(marker.ARMS):
                    meta = data[name][-1]
                    report = dict(lead=lead,seed=meta["seed"],initial=meta["checkpoints"]["x0"],binary=binary,
                                  reference=meta["hashes"]["journal.jsonl"],branches=branches)
                    journal.store(dest/name/str(lead)/"results.json",report)
                    print(name,lead,[(b["demonstrated"],b["tests"]["0"]["new"]) for b in branches.values()],
                          flush=True)
    require(binary==journal.fingerprint(lab/"09/echo-delay"),"build changed")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
