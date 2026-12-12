"""E12. Reconstruct the external tutor without calling its scheduler or reading a blind score."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random

from observatory import journal
from . import contrast_audit as prior, mixed_audit, mixed_score
from .audit import require
from .transfer_audit import archive

TRAIN = prior.TRAIN
NEW = ([s for c in "cfns" for s in (c+"  "," "+c+" ","  "+c,c+" "+c)]
       +[a+" "+b for a in "cfns" for b in "cfns" if a!=b])


def probes(seed):
    items = ["a","d","x","x "," x","xx"," ","  "]+list(TRAIN)+prior.FRESH+NEW
    return random.Random(seed).sample(items,72)


def blocks():
    yield "B","baseline","blind",72,"V64",None
    for arm in "IJH":
        yield arm,"training","lesson",56,"V64",arm
        yield arm,"immediate","blind",72,arm,None


def choose(prefix,pending,turn):
    """Every remaining cue has the same number of earlier visits. Counts suffice."""
    letters = Counter(r["sent"] for r in prefix)
    if letters["a"]==letters["d"]:
        rare = "a" if prefix[-1]["sent"]=="d" else "d"
    else:
        rare = min("ad",key=lambda k:letters[k])
    counts = {c:[r["sent"] for r in prefix if r["cue"]==c] for c in pending}
    require(counts and all(len(v)==turn for v in counts.values()),"unequal visits before tutor decision")
    return max(pending,key=lambda c:(counts[c].count(rare),TRAIN.index(c)))


def examples(arm,rows):
    if arm=="A":
        return prior.examples("A",rows)
    require(arm in ("I","J","H","N") and len(rows)==56,"wrong interleaved schedule")
    mask = {}
    for turn in range(7):
        todo = list(TRAIN if arm=="I" else TRAIN[::-1])
        for j in range(8*turn,8*turn+8):
            cue = choose(rows[:j],todo,turn) if arm=="H" and 1<=turn<=5 else todo[0]
            todo.remove(cue)
            r = rows[j]
            require(cue==r["cue"] and r["sent"] in (None,"a","d"),"wrong cue order or visible reply")
            target = mixed_audit.expected(cue)
            if turn==0:
                mask[cue] = arm!="N" and r["sent"]!=target
            require(r["example"]==(target if mask[cue] and 1<=turn<=5 else None),
                    "wrong aid or example outside the middle five rounds")
    return [mask[s] for s in TRAIN]


def equal_material(j,h):
    require(len(j)==len(h)==56,"missing exercise")
    for a,b in zip(j[:8],h[:8],strict=True):
        require(all(a[key]==b[key] for key in ("cue","sent","example","net")),"different initial round")
    for start in range(0,56,8):
        def material(rows):
            return Counter((r["cue"],r["example"]) for r in rows[start:start+8])
        require(material(j)==material(h),"different material in the two orders")


def schedule(meta,rows):
    require(not meta.get("contrast"),"unexpected earlier protocol")
    table = prior.schedule_from_v64(meta,rows,"weave",probes(meta["seed"]),list(blocks()),examples)
    equal_material(rows[200:256],rows[328:384])
    return table


def ancestry(lab,name,meta):
    folder = lab/"11"/name
    old,rows = archive(folder,journal.fingerprint(lab/"09/echo-stop"))
    prior.schedule(old,rows)
    require(all(old[k]==meta[k] for k in ("iso","seed","layout","hidden","wiring","blank","templates",
                                           "binary","parent_journal"))
            and old["hashes"]["journal.jsonl"]==meta["reference_journal"]
            and meta["checkpoints"]["V64"]==old["checkpoints"]["V64"]==journal.fingerprint(folder/"V64.nvm"),
            "wrong guest or reference state")
    state,carry,base = prior.ancestry(lab,name,old)
    return state,carry,prior.stable(folder,old,rows,base)


def stable(folder,meta,rows,texts):
    path = folder/"stable.jsonl"
    samples = list(map(json.loads,path.read_text().splitlines()))
    require(journal.fingerprint(path)==meta["hashes"]["stable.jsonl"] and len(samples)==28
            and {v["cue"] for v in samples}==set(NEW),"incorrect three-column log")
    complete = prior.confirm(samples,rows,texts)
    require(len(complete)==len(set(complete.values()))==109,"wrong number of distinct images")
    used = {r[k] for r in rows for k in ("before","after","stimulus","demonstration","answer")}
    return {text:key for text,key in complete.items() if key in used}


def audit(lab,name):
    report = prior.check_recording(lab,name,"12",schedule,ancestry,stable)
    grid = report["pixels"]["grid"]
    grid["cursor_x"].append(grid["origin"][0]+3*grid["width"])
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=mixed_score.NAMES)
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
