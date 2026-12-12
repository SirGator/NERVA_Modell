"""E8g. Demonstrate counterexamples to a terminal-width shortcut, then test in isolation."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import journal
from observatory.live import versions
from .audit import require
from .cursor import ProbeScreen, expected, probes
from .lesson import record
from .run import ROOT
from .transfer_audit import archive

ARMS = ("x0","x1","y0","y1")


def demonstrations(arm):
    require(arm in ARMS,"unregistered contrast")
    singles = ("x "," x") if arm[1]=="1" else ("x","x")
    return [singles[(j//2)%2] if j%2==int(arm[0]=="y") else "xx" for j in range(24)]


def units():
    for arm in ARMS:
        yield arm,"training","lesson",24,arm[0]+"450-24",arm
        yield arm,"immediate","blind",26,arm,None


def practice(arm,count,perform):
    cues = demonstrations(arm)
    require(len(cues)==count,"changed dose")
    for j,cue in enumerate(cues):
        perform(j,cue,expected(cue))


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"echo-space"
    build = journal.fingerprint(binary)
    parent = lab/"dose"/name
    dose,_ = archive(parent,build)
    test,_ = archive(lab/"cursor"/name,build)
    require(dose.get("dose") is True and test.get("cursor") is True
            and test["parent_journal"]==dose["hashes"]["journal.jsonl"]
            and all(test[k]==dose[k] for k in ("iso","seed","layout","blank","templates"))
            and dose["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists(),
            "need matched E8e and E8f archives and isolated guest")
    folder = lab/"counter"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    checkpoints = {}
    for key in ("x450-24","y450-24"):
        dest = folder/(key+".nvm")
        shutil.copyfile(parent/dest.name,dest)
        checkpoints[key] = journal.fingerprint(dest)
        require(checkpoints[key]==dose["checkpoints"][key]==test["checkpoints"][key],
                "changed initial state")
    files = ("echo/counter.py","echo/E8g.md","echo/cursor.py","echo/lesson.py","observatory/rig.py",
             "examples/echo.rs","examples/echo/lesson.rs","examples/echo/retina.rs","Cargo.lock")
    meta = dict(seed=dose["seed"],layout=dose["layout"],lesson=True,counter=True,spacing=True,
                source="demonstration",model=None,digest=None,created=time.time(),iso=dose["iso"],
                binary=build,parent_journal=dose["hashes"]["journal.jsonl"],
                probe_journal=test["hashes"]["journal.jsonl"],lags=dict.fromkeys(ARMS,450),
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                blank=dose["blank"],templates=dose["templates"],checkpoints=checkpoints,units=[])
    record(state,folder,binary,meta,units(),practice,screen_type=ProbeScreen,probes=probes,expected=expected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
