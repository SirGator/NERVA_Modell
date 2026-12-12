"""E11. Choose demonstrations from the first observed answer, with time-matched controls."""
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
from . import lesson, repeat, revision, revision_audit, stop_birth
from .audit import require
from .run import ROOT
from .transfer_audit import archive

TRAIN = ("g ","gl"," l","lg","l ","gg"," g","ll")
NOVEL = "cfns"
FRESH = (tuple(s for c in NOVEL for s in (c,c+" "," "+c,c+c))
         +tuple(a+b for a in NOVEL for b in NOVEL if a!=b))
DISPLAYS = revision.DISPLAYS+TRAIN+FRESH
ARMS = ("A","D","U","F")
BLOCK = 7
BUDGET = len(TRAIN)*BLOCK


def target(cue):
    """The teacher's vocabulary contains only these eight exercises."""
    require(cue in TRAIN,"not a training cue")
    return "a" if len(cue.strip())==1 else "d"


def expected(cue):
    if cue in TRAIN:
        return target(cue)
    if cue in FRESH:
        return "a" if len(cue.strip())==1 else "d"
    return revision.expected(cue)


def probes(seed):
    return random.Random(seed).sample(DISPLAYS,len(DISPLAYS))


def units():
    yield "B","baseline","blind",len(DISPLAYS),"V64",None
    for arm in ARMS:
        stage,phase = ("practice","free") if arm=="F" else ("training","lesson")
        yield arm,stage,phase,BUDGET,"V64",arm
        yield arm,"immediate","blind",len(DISPLAYS),arm,None


def practice(arm,count,perform,*,rotated=None):
    """The callback exposes only the displayed answer. No feedback after the lesson."""
    require(type(count) is int and count==BUDGET and arm in ("A","D","U","R","P"),"unknown lesson")
    if arm in ("R","P"):
        require(type(rotated) is tuple and len(rotated)==len(TRAIN)
                and all(type(b) is bool for b in rotated),"missing rotated choices")
    else:
        require(rotated is None,"unexpected demonstration schedule")
    mask = []
    for group,cue in enumerate(TRAIN):
        first = group*BLOCK
        answer = perform(first,cue)
        require(answer in ("a","d",None),"unrecognized visible reply")
        show = (answer!=target(cue) if arm=="A" else rotated[group] if arm in ("R","P") else arm=="D")
        mask.append(show)
        for j in range(1,BLOCK-1):
            perform(first+j,cue,target(cue) if show else None)
        perform(first+BLOCK-1,cue)
    return tuple(mask)


def live(arm,count,perform):
    require(arm in ARMS,"replay only control")
    practice(arm,count,perform)


class Screen(repeat.SettledScreen):
    def write_cue(self,cue):
        require(cue in DISPLAYS,"unregistered exercise")
        for ch in cue:
            self.device.tap(["spc" if ch==" " else ch],"extern",.025)
        time.sleep(.105)
        self.display = cue

    def grab(self,field):
        if self.display in self.references:
            return super().grab(field)
        allowed = (field=="cue" and self.display in TRAIN+FRESH or
                   field=="example" and self.display in {c+target(c) for c in TRAIN})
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
                f"unstable or ambiguous screen {self.display!r}")
        self.references[self.display] = key
        return path,at,key


def references(lab,meta):
    report = json.loads((lab/"10"/f'audit-{meta["seed"]}.json').read_text())
    require(report["journal"]==meta["parent_journal"] and report["binary"]==meta["binary"]
            and report["checkpoints"]["V64"]["sha256"]==meta["checkpoints"]["V64"],"different E10 parent")
    return {s:report["pixels"]["displays"][s] for s in ("",*revision.DISPLAYS)}


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"09/echo-stop"
    parent = lab/"10"/name
    old,rows = archive(parent,journal.fingerprint(binary))
    revision_audit.schedule(old,rows)
    require(name==f'{old["seed"]}-{old["layout"]}' and old["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists()
            and not (state/"explore.sha256").exists(),"need matched E10 guest")
    initial = journal.fingerprint(parent/"V64.nvm")
    require(initial==old["checkpoints"]["V64"]==journal.fingerprint(
            parent.parent/"scale"/name/stop_birth.label(*revision.GUEST)/"V-64.nvm"),"wrong starting graph")
    files = ("echo/contrast.py","echo/E11.md","echo/revision.py","echo/revision_audit.py",
             "echo/repeat.py","echo/lesson.py","echo/tutor.py","observatory/rig.py","examples/echo.rs",
             "examples/echo/width.rs","examples/echo/lesson.rs","Cargo.lock")
    inherited = ("seed","layout","blank","templates","iso","hidden","wiring","binary")
    meta = dict({k:old[k] for k in inherited},lesson=True,contrast=True,field=True,settled=True,
                source="environment",model=None,digest=None,created=time.time(),
                parent_journal=old["hashes"]["journal.jsonl"],revisions=versions(),
                sources={k:journal.fingerprint(ROOT/k) for k in files},units=[],checkpoints={"V64":initial})
    screen = partial(Screen,references=references(lab,meta))
    folder = lab/"11"/name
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
