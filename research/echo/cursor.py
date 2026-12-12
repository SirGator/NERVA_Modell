"""E8f. Independent frozen probes of glyph occupancy and terminal cursor position."""
import argparse
import os
from pathlib import Path
import random
import shutil
import time

from observatory import journal
from observatory.live import versions
from .audit import require
from .lesson import Screen, record
from .run import ROOT
from .transfer_audit import archive

GLYPHS = "xoimvu"
ARMS = ("base","wrong","x300-24","y300-24","x450-24","y450-24")
DISPLAYS = tuple(s for c in GLYPHS for s in (c,c+" "," "+c,c+c))+(" ","  ")


def probes(seed):
    return random.Random(seed).sample(DISPLAYS,len(DISPLAYS))


def expected(cue):
    require(cue in DISPLAYS,"unknown probe")
    return (None,"a","d")[len(cue.strip())]


def units():
    for arm in ARMS:
        yield arm,"immediate","blind",len(DISPLAYS),arm,None


class ProbeScreen(Screen):
    def write_cue(self,cue):
        # The two extra space keys are allowed only as part of this finite
        # set of frozen probes. The separate teacher text filter stays intact.
        require(cue in DISPLAYS,"unregistered probe")
        for ch in cue:
            self.device.tap(["spc" if ch==" " else ch],"extern",.025)
        time.sleep(.105)


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"echo-space"
    build = journal.fingerprint(binary)
    parent,dose = lab/"long"/name,lab/"dose"/name
    old,_ = archive(parent,journal.fingerprint(lab/"echo"))
    spacing,_ = archive(lab/"spacing"/name,build)
    current,_ = archive(dose,build)
    require(old.get("lesson") and old.get("mislead")==12 and current.get("dose") is True
            and spacing["parent_journal"]==old["hashes"]["journal.jsonl"]
            and current["parent_journal"]==spacing["hashes"]["journal.jsonl"]
            and all(current[k]==old[k]==spacing[k] for k in ("iso","seed","layout","blank","templates"))
            and current["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists(),
            "need matched E8b and E8e archives and isolated guest")
    folder = lab/"cursor"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    checkpoints = {}
    for key in ARMS:
        source,meta = (parent,old) if key in ("base","wrong") else (dose,current)
        dest = folder/(key+".nvm")
        shutil.copyfile(source/dest.name,dest)
        checkpoints[key] = journal.fingerprint(dest)
        require(checkpoints[key]==meta["checkpoints"][key],"changed probe state")
    files = ("echo/cursor.py","echo/E8f.md","echo/lesson.py","observatory/rig.py","examples/echo.rs",
             "examples/echo/lesson.rs","examples/echo/retina.rs","Cargo.lock")
    meta = dict(seed=old["seed"],layout=old["layout"],lesson=True,cursor=True,source=None,
                model=None,digest=None,created=time.time(),iso=old["iso"],binary=build,
                parent_journal=current["hashes"]["journal.jsonl"],base_journal=old["hashes"]["journal.jsonl"],
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                blank=old["blank"],templates=old["templates"],checkpoints=checkpoints,units=[])
    record(state,folder,binary,meta,units(),None,screen_type=ProbeScreen,probes=probes,expected=expected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
