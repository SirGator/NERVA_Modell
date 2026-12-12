"""E13. Verify equal-width presentations, actual feedback windows and every unassisted check."""
import argparse
import json
from pathlib import Path
import random

from observatory import journal
from . import contrast_audit as prior, lesson_audit, marker_audit, mixed_audit, mixed_score, weave_audit
from .audit import require
from .transfer_audit import archive

TRAIN = tuple(s.replace("."," ") for s in "g.. gl. .l. l.g ..g .gl l.. lg. .g. g.l ..l .lg".split())
FRESH = [s for letters in ("bk","ku","uv","vb") for s in
         (letters[0].ljust(3),letters[0].center(3),letters[0].rjust(3),
          letters.ljust(3)," ".join(letters),letters.rjust(3))]
BASE = ["a","d","x","x "," x","xx"," ","  "]
NEW = weave_audit.NEW


def probes(seed):
    items = BASE+list(TRAIN)+FRESH+NEW
    require(len(items)==len(set(items))==72,"ambiguous E13 cues")
    return random.Random(seed).sample(items,72)


def blocks():
    yield "B","baseline","blind",72,"V64",None
    for arm in "DCIMF":
        stage,phase = ("practice","free") if arm=="F" else ("training","lesson")
        yield arm,stage,phase,60,"V64",arm
        yield arm,"immediate","blind",72,arm,None


def examples(arm,history):
    """Check policy against earlier observed physical replies, including errors in both attempts."""
    require(arm in tuple("DCIMNQS") and len(history)==60,"invalid exercises")
    examples = 0
    for j,r in enumerate(history):
        cue = TRAIN[j//5]
        require(r["cue"]==cue and r["sent"] in (None,"a","d"),"unexpected exercise or reply")
        example = feedback = None
        if j%5 in (1,3):
            previous = history[j-1]["sent"]
            expected = mixed_audit.expected(cue)
            good = previous==expected
            if arm=="D" or (arm in "CMQS" and not good):
                example = expected
                examples += 1
            if arm in "IMQS":
                if arm=="S":
                    letter = "p" if j%5==1 else "q"
                elif arm=="Q":
                    letter = "q" if good else "p"
                else:
                    letter = "p" if good else "q"
                feedback = dict(text=letter,kind="marker",selection="rule",source="environment",model=None)
        require(r["example"]==example and r["feedback"]==feedback,"wrong example or feedback policy")
    return examples


def schedule(meta,rows):
    require(not meta.get("contrast") and not meta.get("weave"),"overlapping protocols")
    return prior.schedule_from_v64(meta,rows,"grid",probes(meta["seed"]),list(blocks()),examples,markers=True)


def ancestry(lab,name,meta):
    folder = lab/"12"/name
    old,rows = archive(folder,journal.fingerprint(lab/"09/echo-stop"))
    weave_audit.schedule(old,rows)
    require(all(old[k]==meta[k] for k in ("iso","seed","layout","hidden","wiring","blank","templates",
                                           "binary","parent_journal"))
            and old["hashes"]["journal.jsonl"]==meta["reference_journal"]
            and meta["checkpoints"]["V64"]==old["checkpoints"]["V64"]==journal.fingerprint(folder/"V64.nvm"),
            "wrong guest or E12 reference")
    state,carry,base = weave_audit.ancestry(lab,name,old)
    reference = weave_audit.stable(folder,old,rows,base)
    return state,carry,{s:reference[s] for s in ["",*BASE,*NEW]}


def stable(folder,meta,rows,texts):
    path = folder/"stable.jsonl"
    samples = list(map(json.loads,path.read_text().splitlines()))
    require(journal.fingerprint(path)==meta["hashes"]["stable.jsonl"],"different stable reads")
    complete = prior.confirm(samples,rows,texts,markers=True)
    symbols = {r["feedback"]["text"] for r in rows if r["feedback"]}
    expected = {"",*BASE,*TRAIN,*FRESH,*NEW,*(c+mixed_audit.expected(c) for c in TRAIN),*symbols}
    require(symbols and symbols<={"p","q"} and set(complete)==expected
            and len(samples)==48+len(symbols) and len(complete)==len(set(complete.values())),
            "ambiguous or missing E13 images")
    return complete


def device(events,rows,clock):
    data = lesson_audit.verify_actions(events,rows,clock)
    presses = [i for i,e in enumerate(events) if e["origin"]=="teacher" and e["values"]]
    require(len(presses)==48,"missing feedback key")
    windows = []
    for i,r in zip(presses,(r for r in rows if r["feedback"]),strict=True):
        clear = events[i+2]
        lo,hi = r["input_end"],clear["t"]
        require(clear["origin"]=="extern" and clear["values"]==["ctrl","u"]
                and lo+250_000<=hi<r["shown"],"feedback cleared too soon")
        windows.append(dict(i=r["i"],text=r["feedback"]["text"],lo=lo,hi=hi))
    return dict(**data,windows=windows)


def check_video(folder,actions,images,visual,timing):
    timing["feedback"] = marker_audit.marker_video(folder,actions["windows"],images,visual,timing["frames"])


class Numerical(prior.Numerical):
    markers = True


def audit(lab,name):
    report = prior.check_recording(lab,name,"13",schedule,ancestry,stable,
                                   validator=Numerical,device=device,check_video=check_video)
    grid = report["pixels"]["grid"]
    grid["cursor_x"].extend(grid["origin"][0]+i*grid["width"] for i in (3,4))
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=mixed_score.NAMES)
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
