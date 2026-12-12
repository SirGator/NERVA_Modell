"""E12. Interleave visual exercises and select their order from visible responses only."""
import argparse
from collections import Counter
from fractions import Fraction
from functools import partial
import json
import os
from pathlib import Path
import random
import shutil
import time

from observatory import journal
from observatory.live import versions
from . import contrast, contrast_audit, lesson, repeat, revision, stop_birth
from .audit import require
from .run import ROOT
from .transfer_audit import archive

TRAIN = contrast.TRAIN
FRESH = contrast.FRESH
NEW = (tuple(s for c in "cfns" for s in (c+"  "," "+c+" ","  "+c,c+" "+c))
       +tuple(a+" "+b for a in "cfns" for b in "cfns" if a!=b))
DISPLAYS = contrast.DISPLAYS[:8]+TRAIN+FRESH+NEW
ARMS = ("I","J","H")
BUDGET = 56


def expected(cue):
    if cue in NEW:
        return "a" if len(cue.strip())==1 else "d"
    require(cue is None or cue in DISPLAYS,"unknown E12 display")
    return contrast.expected(cue)


def probes(seed):
    return random.Random(seed).sample(DISPLAYS,len(DISPLAYS))


def units():
    yield "B","baseline","blind",72,"V64",None
    for arm in ARMS:
        yield arm,"training","lesson",56,"V64",arm
        yield arm,"immediate","blind",72,arm,None


class Partner:
    """An external smoothed frequency model. Never receives scores or state from a probe."""
    def __init__(self):
        self.by_cue = {s:Counter() for s in TRAIN}
        self.overall = Counter()
        self.last = None

    def observe(self,cue,answer):
        require(cue in self.by_cue and answer in ("a","d",None),"unexpected task or answer")
        self.by_cue[cue][answer] += 1
        self.overall[answer] += 1
        self.last = answer

    def choose(self,remaining):
        require(remaining and set(remaining)<=set(TRAIN),"invalid remaining tasks")
        difference = self.overall["a"]-self.overall["d"]
        rare = "a" if difference<0 or (difference==0 and self.last=="d") else "d"
        def estimate(cue):
            seen = self.by_cue[cue]
            return Fraction(seen[rare]+1,seen.total()+3)
        return max((c for c in reversed(TRAIN) if c in remaining),key=estimate)


def practice(arm,count,perform):
    require(type(count) is int and count==BUDGET and arm in (*ARMS,"N","A"),"wrong lesson")
    if arm=="A":
        return contrast.practice("A",count,perform)
    partner = Partner() if arm=="H" else None
    mask = {}
    for turn in range(7):
        remaining = list(TRAIN if arm=="I" else reversed(TRAIN))
        for slot in range(8):
            middle = 0<turn<6
            cue = partner.choose(remaining) if partner and middle else remaining[0]
            remaining.remove(cue)
            example = contrast.target(cue) if middle and mask[cue] else None
            answer = perform(8*turn+slot,cue,example)
            require(answer in ("a","d",None),"unrecognized visible reply")
            if turn==0:
                mask[cue] = arm!="N" and answer!=contrast.target(cue)
            if partner:
                partner.observe(cue,answer)
    return tuple(mask[c] for c in TRAIN)


def live(arm,count,perform):
    require(arm in ARMS,"replay only control")
    practice(arm,count,perform)


class Screen(repeat.SettledScreen):
    def write_cue(self,cue):
        require(cue in DISPLAYS,"unregistered task")
        for ch in cue:
            self.device.tap(["spc" if ch==" " else ch],"extern",.025)
        time.sleep(.105)
        self.display = cue

    def grab(self,field):
        if self.display in self.references:
            return super().grab(field)
        require(field=="cue" and self.display in NEW,"unknown new display")
        samples = []
        for i in range(3):
            if i:
                time.sleep(.075)
            path,at,key = lesson.Screen.grab(self,field)
            samples.append([at,key])
        with (self.folder/"stable.jsonl").open("a") as log:
            print(journal.compact(dict(cue=self.display,samples=samples)),file=log)
        require(all(k==key for _,k in samples) and key not in self.references.values(),
                f"unstable or ambiguous display {self.display!r}")
        self.references[self.display] = key
        return path,at,key


def references(lab,meta):
    report = json.loads((lab/"11"/f'audit-{meta["seed"]}.json').read_text())
    require(report["journal"]==meta["reference_journal"] and report["binary"]==meta["binary"]
            and report["checkpoints"]["V64"]["sha256"]==meta["checkpoints"]["V64"],"different E11 reference")
    return dict(report["pixels"]["displays"])


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"09/echo-stop"
    parent = lab/"11"/name
    old,rows = archive(parent,journal.fingerprint(binary))
    contrast_audit.schedule(old,rows)
    require(name==f'{old["seed"]}-{old["layout"]}' and old["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists()
            and not (state/"explore.sha256").exists(),"need matched E11 guest")
    initial = journal.fingerprint(parent/"V64.nvm")
    require(initial==old["checkpoints"]["V64"]==journal.fingerprint(
            lab/"10/scale"/name/stop_birth.label(*revision.GUEST)/"V-64.nvm"),"wrong starting graph")
    files = ("echo/weave.py","echo/E12.md","echo/contrast.py","echo/contrast_audit.py",
             "echo/repeat.py","echo/lesson.py","echo/tutor.py","observatory/rig.py","examples/echo.rs",
             "examples/echo/width.rs","examples/echo/lesson.rs","Cargo.lock")
    inherited = ("seed","layout","blank","templates","iso","hidden","wiring","binary","parent_journal")
    meta = dict({k:old[k] for k in inherited},lesson=True,weave=True,field=True,settled=True,
                source="environment",model=None,digest=None,created=time.time(),
                reference_journal=old["hashes"]["journal.jsonl"],revisions=versions(),
                sources={k:journal.fingerprint(ROOT/k) for k in files},units=[],checkpoints={"V64":initial})
    screen = partial(Screen,references=references(lab,meta))
    folder = lab/"12"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    shutil.copyfile(parent/"V64.nvm",folder/"V64.nvm")
    lesson.record(state,folder,binary,meta,units(),live,screen_type=screen,
                  probes=probes,expected=expected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
