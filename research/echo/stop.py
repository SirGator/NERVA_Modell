"""E9f. End instruction using only unaided responses to the three exercises."""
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
from . import delay, lesson, mixed, repeat, stop_birth
from .audit import require
from .run import ROOT

BUDGET = {"S":48,"K":32,"L":48}
ARMS = tuple(BUDGET)
NOVEL = "hjrt"
NEW = tuple(s for c in NOVEL for s in (c,c+" "," "+c,c+c))
MIXED = tuple(a+b for a in NOVEL for b in NOVEL if a!=b)
DISPLAYS = mixed.DISPLAYS+NEW+MIXED


def probes(seed):
    return random.Random(seed).sample(DISPLAYS,len(DISPLAYS))


def expected(cue):
    if cue in NEW or cue in MIXED:
        return "a" if len(cue.strip())==1 else "d"
    return mixed.expected(cue)


def units():
    for arm in ARMS:
        yield arm,"training","lesson",BUDGET[arm],"x0",arm
        yield arm,"immediate","blind",len(DISPLAYS),arm,None


class Mastery:
    """Only the first response of each group is eligible. Errors clear all evidence."""
    def __init__(self):
        self.passed = set()

    def first(self,cue,visible):
        require(cue in repeat.CYCLE and visible in (None,"a","d"),"unknown independent trial")
        if visible==mixed.expected(cue):
            self.passed.add(cue)
        else:
            self.passed.clear()
        return len(self.passed)==3


def practice(arm,count,perform):
    require(arm in BUDGET and type(count) is int and count==BUDGET[arm],"wrong arm or budget")
    stop = Mastery().first if arm=="S" else None
    return repeat.RepeatTutor("P").learn(count,perform,stop_after_first=stop)


class StableScreen(repeat.SettledScreen):
    """For new blind tasks require three identical full RGB reads, then pin their hash."""
    def write_cue(self,cue):
        if cue in NEW or cue in MIXED:
            for ch in cue:
                self.device.tap(["spc" if ch==" " else ch],"extern",.025)
            time.sleep(.105)
            self.display = cue
        else:
            super().write_cue(cue)

    def grab(self,field):
        if self.display in self.references:
            return super().grab(field)
        require(field=="cue" and self.display in NEW+MIXED,"unrecognised exposure")
        samples = []
        for i in range(3):
            if i:
                time.sleep(.075)
            path,at,key = lesson.Screen.grab(self,field)
            samples.append([at,key])
        with (self.folder/"stable.jsonl").open("a") as log:
            print(journal.compact(dict(cue=self.display,samples=samples)),file=log)
        require(all(k==key for _,k in samples) and key not in self.references.values(),
                f"unstable or ambiguous previously unseen display {self.display!r}")
        self.references[self.display] = key
        return path,at,key


def run(state,lab,name):
    os.umask(0o077)
    root = lab/"09"
    binary = root/"echo-stop"
    source,initial = stop_birth.verified(lab,name,stop_birth.GUEST)
    old = json.loads((root/"delay"/name/"meta.json").read_text())
    require(name==f'{old["seed"]}-{old["layout"]}' and old["completed"]
            and old["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists()
            and not (state/"explore.sha256").exists(),"need matched isolated guest")
    files = ("echo/stop.py","echo/E9f.md","echo/stop_birth.py","echo/repeat.py","echo/delay.py",
             "echo/mixed.py","echo/lesson.py","echo/cursor.py","echo/tutor.py","observatory/rig.py",
             "examples/echo.rs","examples/echo/width.rs","examples/echo/lesson.rs","Cargo.lock")
    inherited = ("seed","layout","blank","templates","parent_journal","iso")
    meta = dict({k:old[k] for k in inherited},lesson=True,spacing=False,field=True,marker=True,
                delay=True,lead=delay.LIVE,repeat=True,settled=True,stop=True,
                hidden=stop_birth.GUEST[0],wiring=stop_birth.GUEST[1],binary=journal.fingerprint(binary),
                source="environment",model=None,digest=None,created=time.time(),
                reference_journal=old["hashes"]["journal.jsonl"],
                birth=journal.fingerprint(source.parent/"results.json"),
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                units=[],checkpoints={"x0":initial})
    screen = partial(StableScreen,references=repeat.references(lab,meta))
    folder = root/"stop"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    shutil.copyfile(source,folder/"x0.nvm")
    lesson.record(state,folder,binary,meta,units(),practice,screen_type=screen,
                  probes=probes,expected=expected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
