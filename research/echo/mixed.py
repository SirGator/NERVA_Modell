"""E9a. Replay the two counterexample lessons and test distinct glyphs on frozen branches."""
import argparse
import os
from pathlib import Path
import random
import shutil
import time

from observatory import journal
from observatory.live import versions
from . import cursor, counter
from .audit import require
from .lesson import Screen, record
from .run import ROOT
from .transfer_audit import archive

ARMS = ("x5","x12","y5","y12")
NOVEL = "bekw"
NEW = tuple(s for c in NOVEL for s in (c,c+" "," "+c,c+c))
MIXED = tuple(a+b for a in NOVEL for b in NOVEL if a!=b)
DISPLAYS = cursor.DISPLAYS+NEW+MIXED+("a","d")


def probes(seed):
    return random.Random(seed).sample(DISPLAYS,len(DISPLAYS))


def expected(cue):
    require(cue in DISPLAYS,"unknown mixed probe")
    return cue if cue in ("a","d") else (None,"a","d")[len(cue.strip())]


def demonstrations(arm):
    require(arm in ARMS,"unregistered mixed branch")
    sequence = counter.demonstrations(arm[0]+"1")
    cut = 9 if arm[0]=="x" else 10
    return sequence[:cut] if arm.endswith("5") else sequence[cut:]


def units():
    for arm in ARMS:
        parent = arm[0]+("450-24" if arm.endswith("5") else "5")
        yield arm,"training","lesson",len(demonstrations(arm)),parent,arm
        yield arm,"immediate","blind",len(DISPLAYS),arm,None


def practice(arm,count,perform):
    cues = demonstrations(arm)
    require(len(cues)==count,"changed dose")
    for j,cue in enumerate(cues):
        perform(j,cue,expected(cue))


class MixedScreen(Screen):
    def write_cue(self,cue):
        require(cue in DISPLAYS,"unregistered display")
        for ch in cue:
            self.device.tap(["spc" if ch==" " else ch],"extern",.025)
        time.sleep(.105)


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"08/echo-space"
    build = journal.fingerprint(binary)
    parent = lab/"08/counter"/name
    old,rows = archive(parent,build)
    require(old.get("counter") is True and len(rows)==200 and old["iso"]==
            (state/"iso.sha256").read_text().split()[0] and old["layout"] in ("normal","reverse")
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists(),
            "need matched E8g recording and isolated guest")
    folder = lab/"09"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    checkpoints = {}
    for key in ("x450-24","y450-24"):
        dest = folder/(key+".nvm")
        shutil.copyfile(parent/dest.name,dest)
        checkpoints[key] = journal.fingerprint(dest)
        require(checkpoints[key]==old["checkpoints"][key],"changed E8g state")
    files = ("echo/mixed.py","echo/E9a.md","echo/counter.py","echo/cursor.py","echo/lesson.py",
             "observatory/rig.py","Cargo.lock")
    meta = dict(seed=old["seed"],layout=old["layout"],lesson=True,mixed=True,spacing=True,
                source="demonstration",model=None,digest=None,created=time.time(),iso=old["iso"],
                binary=build,parent_journal=old["hashes"]["journal.jsonl"],lags=dict.fromkeys(ARMS,450),
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                blank=old["blank"],templates=old["templates"],checkpoints=checkpoints,units=[])
    record(state,folder,binary,meta,units(),practice,screen_type=MixedScreen,probes=probes,expected=expected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
