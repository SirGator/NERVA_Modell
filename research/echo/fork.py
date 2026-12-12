"""E15. Cross the order and visibility of the fifth and sixth examples on fresh screens."""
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
from . import grid, lesson, span, span_audit
from .audit import require
from .run import ROOT
from .transfer_audit import archive

TRAIN = span.TRAIN[:6]
FRESH = tuple(item for a,b in zip("fjos","josf",strict=True)
              for item in (a+"  "," "+a+" ","  "+a,a+a+" ",a+" "+a," "+a+a,
                           a+b+" ",a+" "+b," "+a+b))
DISPLAYS = ("a","d")+TRAIN+FRESH
GROUPS = dict(identity="ad",practice=TRAIN,fresh=FRESH)
GUEST = span.GUEST
SINGLE = ("A","B","a","b")
CROSS = ("AB","BA","Ab","Ba","aB","bA","ab","ba")
REPEAT = ("aa","bb","U","V")
ARMS = ("K",)+SINGLE+CROSS+REPEAT+("F",)
DELAY = ("AB","BA","U","V","aa","bb")
LAGS = {a:300 if a in ("K","A","B","AB","BA","aB","bA") else None for a in ARMS}
PREVIOUS = {"U":"a","V":"b"}


def expected(cue):
    if cue in FRESH:
        return "a" if len(cue.strip())==1 else "d"
    require(cue is None or cue in DISPLAYS,"unknown E15 display")
    return span.expected(cue)


def probes(seed):
    return random.Random(seed).sample(DISPLAYS,len(DISPLAYS))


def units():
    yield "Z","baseline","blind",44,"base",None
    for arm in ARMS:
        if arm=="K":
            yield arm,"training","lesson",4,"base",arm
        elif arm=="F":
            yield arm,"practice","free",2,"K",arm
        else:
            parent = "K" if arm in SINGLE else PREVIOUS.get(arm,arm[0])
            yield arm,"training","lesson",1,parent,arm
        yield arm,"immediate","blind",44,arm,None


class Partner:
    """The two independent repeats have access only to their own earlier visible reply."""
    def __init__(self):
        self.visible = {}

    def tasks(self,arm):
        require(arm in ARMS and arm!="F","unknown exercise")
        if arm=="K":
            return [(c,grid.target(c)) for c in TRAIN[:4]]
        key = PREVIOUS.get(arm,arm[-1])
        cue = TRAIN[4 if key.lower()=="a" else 5]
        if arm in PREVIOUS:
            require(key in self.visible,"need the first visible answer")
            show = self.visible[key]!=grid.target(cue)
        else:
            show = key.isupper()
        return [(cue,grid.target(cue) if show else None)]

    def practice(self,arm,count,perform):
        tasks = self.tasks(arm)
        require(type(count) is int and count==len(tasks),"wrong exposure count")
        for j,(cue,example) in enumerate(tasks):
            reply = perform(j,cue,example,None)
            require(reply in (None,"a","d"),"unknown visible response")
            if arm in ("a","b"):
                require(arm not in self.visible,"reused first answer")
                self.visible[arm] = reply


class Screen(span.Screen):
    displays = DISPLAYS
    fresh = FRESH


def references(lab,meta):
    report = json.loads((lab/"14"/f'audit-{meta["seed"]}.json').read_text())
    require(report["journal"]==meta["reference_journal"] and report["binary"]==meta["binary"] and
            report["checkpoints"]["base"]["sha256"]==meta["checkpoints"]["base"],"different E14 reference")
    labels = {"","a","d",*TRAIN,*(c+grid.target(c) for c in TRAIN)}
    known = {s:report["pixels"]["displays"][s] for s in labels}
    require(len(set(known.values()))==15,"missing E14 display")
    return known


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"14/echo-span"
    parent = lab/"14"/name
    old,rows = archive(parent,journal.fingerprint(binary))
    span_audit.schedule(old,rows)
    require(name==f'{old["seed"]}-{old["layout"]}' and old["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists()
            and not (state/"explore.sha256").exists(),"need matched E14 guest")
    initial = journal.fingerprint(parent/"base.nvm")
    require(initial==old["checkpoints"]["base"]==journal.fingerprint(
            lab/"14/scale"/name/"n65536-s101/base.nvm"),"wrong starting graph")
    files = ("echo/fork.py","echo/E15.md","echo/span.py","echo/grid.py","echo/repeat.py","echo/lesson.py",
             "observatory/rig.py","examples/echo.rs","examples/echo/width.rs","examples/echo/lesson.rs",
             "Cargo.lock")
    inherited = ("seed","layout","blank","templates","iso","hidden","wiring","binary")
    meta = dict({k:old[k] for k in inherited},lesson=True,fork=True,field=True,settled=True,spacing=True,
                lags=LAGS,source="environment",model=None,digest=None,created=time.time(),
                reference_journal=old["hashes"]["journal.jsonl"],revisions=versions(),
                sources={k:journal.fingerprint(ROOT/k) for k in files},units=[],checkpoints={"base":initial})
    screen = partial(Screen,references=references(lab,meta))
    folder = lab/"15"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    shutil.copyfile(parent/"base.nvm",folder/"base.nvm")
    lesson.record(state,folder,binary,meta,units(),Partner().practice,screen_type=screen,
                  probes=probes,expected=expected,hold_free=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
