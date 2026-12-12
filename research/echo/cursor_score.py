"""E8f/g. Separate unpadded pairs, glyph occupancy at fixed width and space-only controls."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import cursor, counter
from .audit import require
from .cursor_audit import schedule as cursor_schedule
from .lesson import process
from .lesson_score import Replay
from .order_score import interval
from .spacing_score import relative_arrivals
from .transfer_audit import FROZEN, archive, restore


def scores(replies):
    require(set(replies)==set(cursor.DISPLAYS) and all(v in ("a","d",None) for v in replies.values()),
            "incomplete or unexpected replies")
    groups = {}
    for key,letters in (("x","x"),("o","o"),("new",cursor.GLYPHS[2:]),("all",cursor.GLYPHS)):
        single = sum(replies[c]=="a" for c in letters)
        double = sum(replies[c+c]=="d" for c in letters)
        left = sum(replies[c+" "]=="a" for c in letters)
        right = sum(replies[" "+c]=="a" for c in letters)
        groups[key] = dict(standard=single+double,fixed=left+right+double,
                           unique=single+left+right+double,single=single,double=double,
                           left=left,right=right,complete=single+left+right+double==4*len(letters))
    mismatch = [s for s in cursor.DISPLAYS if replies[" "*len(s)]!=replies[s]]
    return dict(replies=replies,groups=groups,spaces=[replies[" "],replies["  "]],
                silent=sum(v is None for v in replies.values()),disagree=mismatch)


def observed(batch):
    require(len(batch)==26 and all(r["phase"]=="blind" and r["example"] is None
            and r["feedback"] is None and r["expected"]==cursor.expected(r["cue"])
            and r["before"]==r["after"] and r["stimulus"]==r["demonstration"]
            and all(r["net"][k]==0 for k in FROZEN) for r in batch),"invalid blind sample")
    return scores({r["cue"]:r["sent"] for r in batch})


def replay(rec,source,batch,verify=False):
    replies,records = {},[]
    with process(rec.binary,source,"blind") as (decide,observe,_):
        for r in batch:
            sent,net = rec.step(decide,observe,[r[k] for k in ("before","after","stimulus","demonstration")])
            require(all(net[k]==0 for k in FROZEN),"plasticity in retention probe")
            if verify:
                require(sent==r["sent"] and net==r["net"],"frozen trajectory mismatch")
            replies[r["cue"]] = sent
            records.append(dict(cue=r["cue"],sent=sent,net=net))
    return scores(replies),records


def follow(lab,name,meta,probes,dest):
    from .counter_audit import schedule
    binary = lab/"echo-space"
    folder = lab/"counter"/name
    continuation,rows = archive(folder,journal.fingerprint(binary))
    schedule(continuation,rows)
    require(continuation["probe_journal"]==meta["hashes"]["journal.jsonl"]
            and continuation["parent_journal"]==meta["parent_journal"]
            and all(continuation[k]==meta[k] for k in ("seed","layout","iso","templates","blank")),
            "unmatched continuation")
    results = {}
    with TemporaryDirectory() as temp:
        work = Path(temp)
        rec = Replay(lab/"echo",lab/"long"/name,work)
        require(rec.meta["hashes"]["journal.jsonl"]==meta["base_journal"],"mismatched E8b")
        rec.binary = binary
        view = probes[:26]
        rec.files.update(restore(lab/"cursor"/name,[dict(i=r["i"],before=r["before"],
                                after=r["stimulus"],answer=r["answer"]) for r in view],work/"images"))
        reference = [r for r in rec.rows if r["arm"]=="D" and r["stage"]=="interval"]
        for arm in counter.ARMS:
            source = folder/(arm+".nvm")
            initial = arm[0]+"450-24"
            require(journal.fingerprint(source)==continuation["checkpoints"][arm]
                    and meta["checkpoints"][initial]==continuation["checkpoints"][initial],
                    "mismatched checkpoint")
            batch = [r for r in rows if r["arm"]==arm]
            training,blind = batch[:24],batch[24:]
            require([(r["cue"],r["stimulus"]) for r in blind]==[(r["cue"],r["stimulus"]) for r in view],
                    "probe image mismatch")
            immediate = observed(blind)
            require(replay(rec,source,blind,verify=True)[0]==immediate,"immediate response mismatch")
            save = dest/(arm+"-late.nvm")
            free = interval(rec,source,save)
            require(relative_arrivals(free)==relative_arrivals(reference),"different background")
            delayed,records = replay(rec,save,blind)
            archive_file = dest/(arm+".json.gz")
            journal.store(archive_file,dict(free=free,blind=records))
            results[arm] = dict(immediate=immediate,delayed=delayed,late=journal.fingerprint(save),
                                trace=journal.fingerprint(archive_file),
                                matching=sum(r["sent"]==r["expected"] for r in training),
                                teacher=[r["sent"] for r in training],plastic=sum(training[-1]["net"]["edges"]))
    return dict(journal=continuation["hashes"]["journal.jsonl"],branches=results)


def score(lab,name,dest,continued):
    dest.mkdir(parents=True)
    meta,rows = archive(lab/"cursor"/name,journal.fingerprint(lab/"echo-space"))
    cursor_schedule(meta,rows)
    result = dict(seed=meta["seed"],journal=meta["hashes"]["journal.jsonl"],binary=meta["binary"],
                  before={arm:observed([r for r in rows if r["arm"]==arm]) for arm in cursor.ARMS})
    if continued:
        result.update(follow(lab,name,meta,rows,dest))
    journal.store(dest/"results.json",result)
    return result


def compare(results):
    require(sorted(r["seed"] for r in results)==[7811,7813],"missing guest")
    return {k:{phase:all(r["branches"][s+k][phase]["groups"]["new"]["complete"]
                         for r in results for s in "xy") for phase in ("immediate","delayed")}
            for k in "01"}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--continue-study",action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    args.dest.mkdir(parents=True)
    results = [score(args.lab.resolve(),name,args.dest/name,args.continue_study)
               for name in ("7811-normal","7813-reverse")]
    if args.continue_study:
        comparison = compare(results)
        journal.store(args.dest/"comparison.json",comparison)
        print(journal.compact(comparison))
