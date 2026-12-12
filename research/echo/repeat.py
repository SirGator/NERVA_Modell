"""E9e. An external tutor repeats demonstrations until the learner can respond without one."""
import argparse
from functools import partial
import json
import os
from pathlib import Path
import shutil
import time

from observatory import journal
from observatory.live import versions
from . import delay, delay_audit, mixed
from .audit import require
from .lesson import record
from .run import ROOT
from .transfer_audit import archive

ARMS = ("R","N","P","Q")
CYCLE = ("x ","xx"," x","xx")
BUDGET = 48


def units():
    for arm in ARMS:
        yield arm,"training","lesson",BUDGET,"x0",arm
        yield arm,"immediate","blind",len(mixed.DISPLAYS),arm,None


class RepeatTutor:
    """Observe an exercise and its typed reply. A demonstration never counts as independent success."""
    def __init__(self,arm):
        require(arm in ARMS,"unknown repetition condition")
        self.arm = arm
        self.dose = dict.fromkeys(CYCLE,1)

    def marker(self,cue,visible):
        require(visible in (None,"a","d") and cue in self.dose,"invalid observed reply")
        if self.arm=="N":
            return None
        correct = visible==mixed.expected(cue)
        key = "p" if correct!=(self.arm=="Q") else "q"
        return dict(source="environment",selection="rule",model=None,kind="marker",text=key)

    def learn(self,count,perform,*,stop_after_first=None):
        require(type(count) is int and count>0,"invalid lesson budget")
        j,group = 0,0
        while j<count:
            cue = CYCLE[group%len(CYCLE)]
            target = mixed.expected(cue)
            group += 1
            reply = perform(j,cue)
            j += 1
            if stop_after_first is not None and stop_after_first(cue,reply):
                return j
            if reply==target:
                self.dose[cue] = 1
                continue
            if j==count:
                break
            for _ in range(min(self.dose[cue],count-j-1)):
                reply = perform(j,cue,target,self.marker(cue,reply))
                j += 1
            reply = perform(j,cue,None,self.marker(cue,reply))
            j += 1
            self.dose[cue] = 1 if self.arm=="R" or reply==target else min(8,2*self.dose[cue])
        return j


def practice(arm,count,perform):
    require(count==BUDGET,"wrong teaching duration")
    RepeatTutor(arm).learn(count,perform)


class SettledScreen(mixed.MixedScreen):
    """Wait for the guest to finish painting the keys already typed, before exposing a frame."""
    def __init__(self,*args,references):
        super().__init__(*args)
        self.references = references
        self.display = ""

    def clear(self):
        super().clear()
        self.display = ""

    def write_cue(self,cue):
        super().write_cue(cue)
        self.display = cue

    def write(self,text,origin):
        super().write(text,origin)
        self.display += text

    def grab(self,field):
        # The host can check only the display it has just produced. The
        # action check is downstream of the learner's completed decision.
        for _ in range(12):
            path,at,key = super().grab(field)
            if key==self.references[self.display]:
                return path,at,key
            with (self.folder/"incomplete.jsonl").open("a") as log:
                print(journal.compact(dict(field=field,t=at,frame=key,
                                           expected=self.references[self.display])),file=log)
            time.sleep(.075)
        raise ValueError(f"unfinished guest display at {field}")


def references(lab,meta):
    images = {}
    for kind,key in (("delay","reference_journal"),("field","parent_journal")):
        report = json.loads((lab/"09"/kind/f'audit-{meta["seed"]}.json').read_text())
        require(report["journal"]==meta[key],"different source for display checks")
        for text,sha in report["pixels"]["displays"].items():
            require(images.setdefault(text,sha)==sha,"different images for same display")
    require(images[""]==meta["blank"] and all(images[v]==k for k,v in meta["templates"].items() if v),
            "different input line or typed effects")
    return images


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"09/echo-delay"
    parent = lab/"09/delay"/name
    old,rows = archive(parent,journal.fingerprint(binary))
    delay_audit.schedule(old,rows)
    require(not old.get("repeat") and name==f'{old["seed"]}-{old["layout"]}'
            and old["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists()
            and not (state/"explore.sha256").exists(),"need matched E9d recording and isolated guest")
    initial = journal.fingerprint(parent/"x0.nvm")
    require(initial==old["checkpoints"]["x0"],"changed E9d initial state")
    files = ("echo/repeat.py","echo/E9e.md","echo/delay.py","echo/field.py","echo/mixed.py",
             "echo/lesson.py","echo/cursor.py","echo/tutor.py","observatory/rig.py","Cargo.lock")
    inherited = ("seed","layout","hidden","wiring","blank","templates","parent_journal","iso","binary")
    meta = dict({k:old[k] for k in inherited},lesson=True,spacing=False,field=True,marker=True,
                delay=True,lead=delay.LIVE,repeat=True,source="environment",model=None,digest=None,
                created=time.time(),reference_journal=old["hashes"]["journal.jsonl"],
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                units=[],checkpoints={"x0":initial})
    meta["settled"] = True
    screen = partial(SettledScreen,references=references(lab,meta))
    folder = lab/"09/repeat"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    shutil.copyfile(parent/"x0.nvm",folder/"x0.nvm")
    record(state,folder,binary,meta,units(),practice,screen_type=screen,
           probes=mixed.probes,expected=mixed.expected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
