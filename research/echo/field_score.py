"""E9b. Matched counterfactual networks from their first spontaneous decision."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack
from functools import partial
import gzip
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import field, mixed
from .audit import require
from .lesson import process
from .mixed_score import FIELDS, INTERVALS, NAMES, free, inputs, probe
from .spacing_score import relative_arrivals
from .transfer_audit import archive

EXTRA = 1156
CONDITIONS = ((0,0),)+tuple((n,seed) for n in field.WIDTHS[1:] for seed in field.SEEDS)


def label(count,seed):
    require((count,seed) in CONDITIONS,"unknown field condition")
    return f"n{count}-s{seed}"


def stimulus_set(lab,name,work):
    """Match every teaching volley to a complete earlier guest frame before running a learner."""
    rec,meta,rows = inputs(lab,name,work)
    path = lab/"08"
    spacing,first = archive(path/"spacing"/name,journal.fingerprint(rec.binary))
    dose,second = archive(path/"dose"/name,journal.fingerprint(rec.binary))
    previous,_ = archive(path/"counter"/name,journal.fingerprint(rec.binary))
    require(spacing["parent_journal"]==rec.meta["hashes"]["journal.jsonl"] and
            dose["parent_journal"]==spacing["hashes"]["journal.jsonl"] and
            previous["parent_journal"]==dose["hashes"]["journal.jsonl"] and
            meta["parent_journal"]==previous["hashes"]["journal.jsonl"],"wrong family of recordings")
    streams = dict(base=[r for r in rec.rows if r["stage"]=="calibration"],
                   wrong=[r for r in rec.rows if r["stage"]=="mislead"])
    for initial in "xy":
        streams[initial+"0"] = [r for source,arm in ((first,initial+"450"),(second,initial+"450-24"))
                                for r in source if r["phase"]=="lesson" and r["arm"]==arm]
    for arm in mixed.ARMS:
        streams[arm] = [r for r in rows if r["phase"]=="lesson" and r["arm"]==arm]
    require(len(streams["base"])==32,"missing free exploration")
    for arm in field.LAGS:
        batch = streams[arm]
        require([(r["cue"],r["example"]) for r in batch]==field.demonstrations(arm,meta["layout"])
                and all(r["before"]==r["after"]==meta["blank"] and r["feedback"] is None
                        and all(r[k] in rec.files for k in FIELDS) for r in batch),"invalid demonstration history")
    views = {a:[r for r in rows if r["arm"]==a and r["phase"]=="blind"] for a in mixed.ARMS}
    require(all([(r["cue"],r["stimulus"]) for r in b]==[(r["cue"],r["stimulus"]) for r in views["x5"]]
                for b in views.values()),"unmatched probes")
    rec.binary = lab/"09/echo-field"
    return rec,meta,streams,views


def teach(rec,initial,state,run,rows,lag):
    records = []
    with run(rec.binary,initial,"lesson",state,lag=lag) as (decide,observe,_):
        for row in rows:
            sent,net = rec.step(decide,observe,[row[k] for k in FIELDS])
            records.append(dict(sent=sent,net=net))
    return records


def exposure(records,source):
    """Count cells with a spike before the choice separately from later action effects."""
    early,active = set(),set()
    for r in records:
        net = r["net"]
        for t,k in net["spikes"]:
            if k>=EXTRA:
                active.add(k)
                if t<=net["start"]+620:
                    early.add(k)
    return dict(pre_choice=len(early),active=len(active),plastic=sum(records[-1]["net"]["edges"]),
                same=sum(r["sent"]==s["sent"] for r,s in zip(records,source,strict=True)),
                replies=[r["sent"] for r in records],
                silent=sum(r["sent"] is None for r in records))


def store_trace(dest,key,records):
    path = dest/(key+".json.gz")
    journal.store(path,records)
    return journal.fingerprint(path)


def exercise(context,count,wiring,dest):
    rec,meta,streams,views = context
    dest.mkdir()
    run = partial(process,field=(count,wiring))
    results,checkpoints = {},{}
    for arm,_,phase,n,parent,child in field.units():
        if phase=="blind":
            continue
        initial = dest/(parent+".nvm") if parent else rec.seed
        state = dest/(child+".nvm")
        if parent:
            require(journal.fingerprint(initial)==checkpoints[parent],"changed branch")
        if phase=="free":
            records = free(rec,initial,state,n,run=run)
            require(relative_arrivals(records)==relative_arrivals(streams[arm]),"different calibration background")
        else:
            records = teach(rec,initial,state,run,streams[arm],field.LAGS[arm])
        require(len(records)==n and all(r["net"]["neurons"]==count+EXTRA for r in records),
                "incorrect field size or dose")
        checkpoints[arm] = journal.fingerprint(state)
        trace = store_trace(dest,arm+"-learn",records)
        view = views.get(arm,views["x5"])
        scores,raw = probe(rec,state,view,run=run)
        result = dict(training=exposure(records,streams[arm]),trace=trace,tests={"0":scores},
                      probes={"0":store_trace(dest,arm+"-blind",raw)})
        results[arm] = result
        if arm not in mixed.ARMS:
            continue
        # The free continuation is a separate branch. The next lesson always
        # resumes from the original plastic state, never from a test or this fork.
        previous = 0
        for end in INTERVALS:
            target = dest/f"{arm}-{end}.nvm"
            extension = free(rec,state,target,end-previous,run=run)
            after,raw = probe(rec,target,view,run=run)
            result["tests"][str(end)] = after
            result["probes"][str(end)] = store_trace(dest,f"{arm}-{end}",dict(free=extension,blind=raw))
            checkpoints[f"{arm}-{end}"] = journal.fingerprint(target)
            state,previous = target,end
    data = dict(seed=rec.seed,layout=meta["layout"],hidden=count,wiring=wiring,
                binary=journal.fingerprint(rec.binary),journal=meta["hashes"]["journal.jsonl"],
                checkpoints=checkpoints,branches=results)
    journal.store(dest/"results.json",data)
    return data


def load_trace(dest,key,digest):
    path = dest/(key+".json.gz")
    require(journal.fingerprint(path)==digest,"altered neural trace")
    return json.loads(gzip.decompress(path.read_bytes()))


def run(lab,dest,jobs):
    require(1<=jobs<=12,"invalid worker count")
    dest.mkdir(parents=True)
    with ExitStack() as stack:
        contexts = {}
        for name in NAMES:
            (dest/name).mkdir()
            work = Path(stack.enter_context(TemporaryDirectory()))
            contexts[name] = stimulus_set(lab,name,work)
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = {}
            # Start large networks first to leave room for the smaller controls.
            for n,w in reversed(CONDITIONS):
                for name in NAMES:
                    key = label(n,w)
                    future = pool.submit(exercise,contexts[name],n,w,dest/name/key)
                    futures[future] = (name,key)
            for future in as_completed(futures):
                result = future.result()
                print(*futures[future],[result["branches"][a]["tests"]["0"]["new"]
                                         for a in mixed.ARMS],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
