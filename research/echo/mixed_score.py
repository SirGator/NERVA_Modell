"""E9a. Score disjoint glyph families and measure retention after continuous free experience."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import mixed, cursor
from .audit import require
from .lesson import process
from .lesson_score import Replay
from .mixed_audit import schedule
from .spacing_score import relative_arrivals
from .transfer_audit import FROZEN, archive, restore

NAMES = ("7811-normal","7813-reverse")
INTERVALS = (32,128,512)
GROUPS = dict(previous=tuple(c for c in cursor.DISPLAYS if c.strip()),
              single=tuple(c for c in mixed.NEW if len(c.strip())==1),
              double=tuple(c for c in mixed.NEW if len(c.strip())==2),
              mixed=mixed.MIXED,own=("a","d"))
FIELDS = ("before","after","stimulus","demonstration")


def scores(replies):
    require(set(replies)==set(mixed.DISPLAYS) and all(v in ("a","d",None) for v in replies.values()),
            "missing or unknown probe")
    hits = {k:sum(replies[c]==mixed.expected(c) for c in group) for k,group in GROUPS.items()}
    new = sum(hits[k] for k in ("single","double","mixed"))
    return dict(hits=hits,new=new,complete=new==28,replies=replies,
                unscored=[replies[" "],replies["  "]],silent=sum(v is None for v in replies.values()))


def probe(rec,state,view,*,verify=False,run=process):
    """Only cue pixels on a frozen copy. Derive each effect from its own new choice."""
    require([r["cue"] for r in view]==mixed.probes(rec.seed) and all(
            r["phase"]=="blind" and r["before"]==r["after"]==rec.templates[None]
            and r["stimulus"]==r["demonstration"] and r["example"] is None
            and r["feedback"] is None for r in view),"invalid mixed probe")
    answers,records = {},[]
    with run(rec.binary,state,"blind") as (decide,observe,_):
        for row in view:
            sent,net = rec.step(decide,observe,[row[k] for k in FIELDS])
            require(all(net[k]==0 for k in FROZEN),"plasticity during probe")
            if verify:
                require(net==row["net"] and sent==row["sent"],"blind replay mismatch")
            answers[row["cue"]] = sent
            records.append(dict(cue=row["cue"],sent=sent,net=net))
    return scores(answers),records


def free(rec,source,target,steps,*,run=process):
    blank = rec.files[rec.templates[None]]
    records = []
    with run(rec.binary,source,"free",target) as (decide,observe,_):
        for _ in range(steps):
            action = decide(blank,blank,blank,blank)
            port = action["choice"]
            sent = rec.table[port] if port is not None else None
            net = observe(rec.files[rec.templates[sent]])
            require(port==net["choice"] and net["views"]==[[],[],[]],"invalid exploration")
            records.append(dict(sent=sent,net=net,noise=action["noise"]))
    return records


def inputs(lab,name,work):
    rec = Replay(lab/"08/echo",lab/"08/long"/name,work)
    rec.binary = lab/"08/echo-space"
    folder = lab/"09"/name
    meta,rows = archive(folder,journal.fingerprint(rec.binary))
    schedule(meta,rows)
    require(meta["seed"]==rec.seed and all(meta[k]==rec.meta[k]
            for k in ("blank","templates","iso","layout")),"mismatched E8b guest")
    extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"]) for r in rows]
    rec.files.update(restore(folder,rows+extra,work/"mixed"))
    return rec,meta,rows


def trace(lab,name,arm,rec,meta,rows,dest):
    state = lab/"09"/name/(arm+".nvm")
    start = journal.fingerprint(state)
    require(meta["checkpoints"][arm]==start,"changed intermediate state")
    previous = lab/"08/counter/trajectory"/name
    old = json.loads((previous/"results.json").read_text())
    key = arm[0]+"1"
    trace_file = previous/(key+".json.gz")
    require(old["journal"]==meta["parent_journal"] and old["binary"]==meta["binary"] and
            old["branches"][key]["trace"]==journal.fingerprint(trace_file),"changed prior trajectory")
    step = (9 if arm[0]=="x" else 10) if arm.endswith("5") else 24
    reference = json.loads(gzip.decompress(trace_file.read_bytes()))[step-1]
    require(reference["step"]==step and reference["state"]==start,"wrong E8g time point")
    view = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
    first,blind = probe(rec,state,view,verify=True)
    require(all(first["replies"][r["cue"]]==r["sent"] for r in reference["immediate"]),
            "previous answers did not replicate")
    tests,records,noise = {"0":first},[dict(step=0,blind=blind)], []
    last = 0
    for end in INTERVALS:
        target = dest/f"{arm}-{end}.nvm"
        actions = free(rec,state,target,end-last)
        noise.extend(relative_arrivals(actions))
        after,blind = probe(rec,target,view)
        digest = journal.fingerprint(target)
        if end==32:
            require(actions==reference["free"] and digest==reference["late"]
                    and all(after["replies"][r["cue"]]==r["sent"] for r in reference["delayed"]),
                    "E8g retention mismatch")
        tests[str(end)] = after
        records.append(dict(step=end,free=actions,blind=blind,sha256=digest))
        state,last = target,end
    path = dest/(arm+".json.gz")
    journal.store(path,records)
    return dict(tests=tests,trace=journal.fingerprint(path),state=start,step=step),noise


def score(lab,name,dest):
    dest.mkdir(parents=True)
    with TemporaryDirectory() as temp:
        rec,meta,rows = inputs(lab,name,Path(temp))
        branches,background = {},None
        for arm in mixed.ARMS:
            branches[arm],noise = trace(lab,name,arm,rec,meta,rows,dest)
            if background is not None:
                require(background==noise,"different spontaneous impulses")
            background = noise
        result = dict(seed=rec.seed,binary=meta["binary"],journal=meta["hashes"]["journal.jsonl"],
                      branches=branches,free=len(background),quiet_windows=background.count([]))
        journal.store(dest/"results.json",result)
        return result


def compare(results):
    require(sorted(r["seed"] for r in results)==[7811,7813],"both guests required")
    report = {}
    for dose in ("5","12"):
        arms = [r["branches"][first+dose] for first in "xy" for r in results]
        report[dose] = {}
        for step in (0,*INTERVALS):
            tests = [a["tests"][str(step)] for a in arms]
            report[dose][str(step)] = dict(hits={g:sum(t["hits"][g] for t in tests) for g in GROUPS},
                                           new=sum(t["new"] for t in tests),
                                           complete=all(t["complete"] for t in tests))
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    args.dest.mkdir(parents=True)
    def run(name):
        return score(args.lab.resolve(),name,args.dest/name)
    with ThreadPoolExecutor(max_workers=2) as pool:
        comparison = compare(list(pool.map(run,NAMES)))
    journal.store(args.dest/"comparison.json",comparison)
    print(journal.compact(comparison))
