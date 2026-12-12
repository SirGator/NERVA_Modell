"""E13. Position-complete triples with examples and visible feedback on alternating visits."""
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
from . import lesson, repeat, revision, stop_birth, weave, weave_audit
from .audit import require
from .run import ROOT
from .transfer_audit import archive

TRAIN = ("g  ","gl "," l ","l g","  g"," gl","l  ","lg "," g ","g l","  l"," lg")
FRESH = tuple(item for a,b in zip("bkuv","kuvb",strict=True)
              for item in (a+"  "," "+a+" ","  "+a,a+b+" ",a+" "+b," "+a+b))
NEW = weave.NEW
DISPLAYS = weave.DISPLAYS[:8]+TRAIN+FRESH+NEW
ARMS = tuple("DCIMF")
CONTROLS = tuple("NQS")
BUDGET = 60


def target(cue):
    require(cue in TRAIN,"not an exercise")
    return "a" if len(cue.strip())==1 else "d"


def expected(cue):
    """External scoring only. No test item is accepted by the teacher."""
    if cue in TRAIN:
        return target(cue)
    if cue in FRESH:
        return "a" if len(cue.strip())==1 else "d"
    require(cue is None or cue in DISPLAYS,"unknown E13 display")
    return weave.expected(cue)


def probes(seed):
    return random.Random(seed).sample(DISPLAYS,len(DISPLAYS))


def units():
    yield "B","baseline","blind",72,"V64",None
    for arm in ARMS:
        stage,phase = ("practice","free") if arm=="F" else ("training","lesson")
        yield arm,stage,phase,BUDGET,"V64",arm
        yield arm,"immediate","blind",72,arm,None


class Partner:
    """Respond only to the last unaided screen within the current five visits."""
    def __init__(self,arm):
        require(arm in (*ARMS,*CONTROLS) and arm!="F","unknown lesson")
        self.arm = arm

    def review(self,cue,visit,visible):
        require(visit in (2,4) and visible in (None,"a","d"),"invalid response or intervention time")
        correct = target(cue)
        hit = visible==correct
        example = correct if self.arm=="D" or (not hit and self.arm in "CMQS") else None
        if self.arm in "DCN":
            return example,None
        show_p = visit==2 if self.arm=="S" else hit != (self.arm=="Q")
        return example,dict(source="environment",selection="rule",model=None,kind="marker",
                            text="p" if show_p else "q")


def practice(arm,count,perform):
    require(type(count) is int and count==BUDGET,"wrong lesson duration")
    teacher = Partner(arm)
    for group,cue in enumerate(TRAIN):
        answer = None
        for visit in range(1,6):
            help_pair = teacher.review(cue,visit,answer) if visit in (2,4) else (None,None)
            answer = perform(5*group+visit-1,cue,*help_pair)
            require(answer in ("a","d",None),"unrecognized visible reply")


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
        allowed = (field=="cue" and self.display in TRAIN+FRESH or
                   field=="example" and self.display in {c+target(c) for c in TRAIN} or
                   field=="after" and self.display in ("p","q"))
        require(allowed,"unregistered new screen")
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
    report = json.loads((lab/"12"/f'audit-{meta["seed"]}.json').read_text())
    require(report["journal"]==meta["reference_journal"] and report["binary"]==meta["binary"]
            and report["checkpoints"]["V64"]["sha256"]==meta["checkpoints"]["V64"],"different E12 reference")
    return {s:report["pixels"]["displays"][s] for s in ("",*DISPLAYS[:8],*NEW)}


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"09/echo-stop"
    parent = lab/"12"/name
    old,rows = archive(parent,journal.fingerprint(binary))
    weave_audit.schedule(old,rows)
    require(name==f'{old["seed"]}-{old["layout"]}' and old["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists()
            and not (state/"explore.sha256").exists(),"need matched E12 guest")
    initial = journal.fingerprint(parent/"V64.nvm")
    require(initial==old["checkpoints"]["V64"]==journal.fingerprint(
            lab/"10/scale"/name/stop_birth.label(*revision.GUEST)/"V-64.nvm"),"wrong starting graph")
    files = ("echo/grid.py","echo/E13.md","echo/weave.py","echo/weave_audit.py","echo/contrast.py",
             "echo/repeat.py","echo/lesson.py","echo/tutor.py","observatory/rig.py","examples/echo.rs",
             "examples/echo/width.rs","examples/echo/lesson.rs","Cargo.lock")
    inherited = ("seed","layout","blank","templates","iso","hidden","wiring","binary","parent_journal")
    meta = dict({k:old[k] for k in inherited},lesson=True,grid=True,field=True,settled=True,
                source="environment",model=None,digest=None,created=time.time(),
                reference_journal=old["hashes"]["journal.jsonl"],revisions=versions(),
                sources={k:journal.fingerprint(ROOT/k) for k in files},units=[],checkpoints={"V64":initial})
    screen = partial(Screen,references=references(lab,meta))
    folder = lab/"13"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    shutil.copyfile(parent/"V64.nvm",folder/"V64.nvm")
    lesson.record(state,folder,binary,meta,units(),live,screen_type=screen,
                  probes=probes,expected=expected,hold_free=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
