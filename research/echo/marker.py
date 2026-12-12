"""E9c. Visible p/q feedback and an example only after an observed first error."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import journal
from observatory.live import versions
from . import field, mixed
from .audit import require
from .lesson import record
from .run import ROOT
from .transfer_audit import archive

ARMS = ("N","P","Q","S")
CUES = ("x ","xx"," x","xx")*2
SHAM = "ppqqqqpp"


def units():
    for arm in ARMS:
        yield arm,"training","lesson",24,"x0",arm
        yield arm,"immediate","blind",56,arm,None


class MarkerTutor:
    """Host only. No handle to the simulator, motor interface or test protocol."""
    def __init__(self,arm):
        require(arm in ARMS,"unknown marker condition")
        self.arm = arm

    def review(self,group,position,visible):
        require(0<=group<len(CUES) and position in (1,2) and visible in ("a","d",None),
                "invalid observation")
        target = mixed.expected(CUES[group])
        show = target if position==1 and visible!=target else None
        if self.arm=="N":
            return show,None
        if self.arm=="S":
            symbol = SHAM[group]
            if position==2:
                symbol = "q" if symbol=="p" else "p"
        else:
            symbol = "p" if (self.arm=="P")==(visible==target) else "q"
        return show,dict(source="environment",selection="rule",model=None,kind="marker",text=symbol)


def practice(arm,count,perform):
    require(count==3*len(CUES),"unexpected number of exercises")
    teacher = MarkerTutor(arm)
    for group,cue in enumerate(CUES):
        visible = perform(3*group,cue)
        for position in (1,2):
            example,feedback = teacher.review(group,position,visible)
            visible = perform(3*group+position,cue,example,feedback)


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"09/echo-field"
    build = journal.fingerprint(binary)
    parent = lab/"09/field"/name
    old,rows = archive(parent,build)
    require(old.get("field") is True and len(rows)==364 and old["hidden"]==field.HIDDEN
            and old["wiring"]==field.WIRING and old["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists(),
            "need matched E9b recording and isolated guest")
    folder = lab/"09/marker"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    shutil.copyfile(parent/"x0.nvm",folder/"x0.nvm")
    initial = journal.fingerprint(folder/"x0.nvm")
    require(initial==old["checkpoints"]["x0"],"changed E9b state")
    files = ("echo/marker.py","echo/E9c.md","echo/field.py","echo/mixed.py","echo/lesson.py",
             "echo/cursor.py","echo/tutor.py","observatory/rig.py","Cargo.lock")
    meta = dict(seed=old["seed"],layout=old["layout"],lesson=True,spacing=False,field=True,marker=True,
                hidden=old["hidden"],wiring=old["wiring"],source="environment",model=None,digest=None,
                created=time.time(),iso=old["iso"],binary=build,parent_journal=old["hashes"]["journal.jsonl"],
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                units=[],checkpoints={"x0":initial},blank=old["blank"],templates=old["templates"])
    record(state,folder,binary,meta,units(),practice,screen_type=mixed.MixedScreen,
           probes=mixed.probes,expected=mixed.expected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
