"""E10. Let the guest reveal or clear the result of its own spontaneous action."""
import argparse
from functools import partial
import json
import os
from pathlib import Path
import random
import shutil
import time

from observatory import journal
from observatory.live import versions
from . import lesson, stop, stop_audit, stop_birth
from .audit import require
from .run import ROOT
from .transfer_audit import archive

DOSE = 36
GAP = 600
GUEST = (32768,101)
CLEARED = ("C16","C64")
DISPLAYS = ("a","d","x","x "," x","xx"," ","  ")+stop.NEW+stop.MIXED


def expected(cue):
    require(cue is None or cue in DISPLAYS,"unregistered E10 display")
    return None if cue is None else stop.expected(cue)


def probes(seed):
    return random.Random(seed).sample(DISPLAYS,len(DISPLAYS))


def units():
    yield "B","baseline","blind",len(DISPLAYS),"K",None
    yield "wrong","mislead","lesson",DOSE,"K","W"
    yield "W","immediate","blind",len(DISPLAYS),"W",None
    for branch in "VC":
        parent = "W"
        for end,count in ((16,16),(64,48)):
            arm = branch+str(end)
            yield arm,"practice","free",count,parent,arm
            yield arm,"immediate","blind",len(DISPLAYS),arm,None
            parent = arm


def demonstration(seed,j):
    require(seed in (7811,7813) and type(j) is int and 0<=j<DOSE,"wrong demonstration")
    return ("a","d") if (j+(seed==7813))%2==0 else ("d","a")


def practice(seed,arm,count,perform):
    require(arm=="wrong" and count==DOSE,"teacher outside E10 demonstrations")
    for j in range(count):
        perform(j,*demonstration(seed,j))


def references(lab,meta):
    stop_report = json.loads((lab/"09/stop"/f'audit-{meta["seed"]}.json').read_text())
    own = json.loads((lab/"08/long"/f'audit-{meta["seed"]}.json').read_text())
    require(stop_report["journal"]==meta["parent_journal"] and own["journal"]==meta["reference_journal"]
            and stop_report["binary"]==meta["binary"],"wrong guest images")
    images = {c:stop_report["pixels"]["displays"][c] for c in ("",*DISPLAYS)}
    for c in ("","a","d","ad","da"):
        key = own["pixels"]["displays"][c]
        require(images.setdefault(c,key)==key,"different input line in E8b")
    require(len(set(images.values()))==len(images) and images[""]==meta["blank"]
            and all(images[v]==k for k,v in meta["templates"].items() if v),"ambiguous input or reply")
    return images


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"09/echo-stop"
    parent = lab/"09/stop"/name
    old,rows = archive(parent,journal.fingerprint(binary))
    stop_audit.schedule(old,rows)
    require(name==f'{old["seed"]}-{old["layout"]}' and (old["hidden"],old["wiring"])==GUEST
            and old["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists()
            and not (state/"explore.sha256").exists(),"need matched E9f guest")
    initial = journal.fingerprint(parent/"K.nvm")
    require(initial==old["checkpoints"]["K"]==journal.fingerprint(
            parent.parent/"scale"/name/stop_birth.label(*GUEST)/"K.nvm"),"wrong starting graph")
    files = ("echo/revision.py","echo/E10.md","echo/stop.py","echo/stop_birth.py","echo/repeat.py",
             "echo/mixed.py","echo/lesson.py","echo/cursor.py","echo/tutor.py","observatory/rig.py",
             "examples/echo.rs","examples/echo/width.rs","examples/echo/lesson.rs","Cargo.lock")
    inherited = ("seed","layout","blank","templates","iso","hidden","wiring","binary")
    meta = dict({k:old[k] for k in inherited},lesson=True,spacing=True,field=True,revision=True,
                settled=True,lags={"wrong":GAP},source="demonstration",model=None,digest=None,
                created=time.time(),parent_journal=old["hashes"]["journal.jsonl"],
                reference_journal=journal.fingerprint(lab/"08/long"/name/"journal.jsonl"),
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                units=[],checkpoints={"K":initial})
    screen = partial(stop.StableScreen,references=references(lab,meta))
    folder = lab/"10"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    shutil.copyfile(parent/"K.nvm",folder/"K.nvm")
    lesson.record(state,folder,binary,meta,units(),partial(practice,meta["seed"]),screen_type=screen,
                  probes=probes,expected=expected,after_clear=CLEARED,hold_free=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
