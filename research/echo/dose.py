"""E8e. Continue plastic E8d branches with equal numbers of visible examples."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import journal
from observatory.live import versions
from . import spacing
from .audit import require
from .lesson import record
from .run import ROOT
from .transfer_audit import archive

BASES = ("x300","y300","x450","y450")
ARMS = tuple(f"{base}-{n}" for base in BASES for n in (24,36))


def demonstrations(arm):
    require(arm in ARMS,"unregistered dose")
    return spacing.demonstrations(arm.split("-")[0])


def units():
    for arm in ARMS:
        base,n = arm.split("-")
        yield arm,"training","lesson",12,f"{base}-{int(n)-12}",arm
        yield arm,"immediate","blind",12,arm,None


def practice(arm,count,perform):
    require(arm in ARMS,"unregistered dose")
    spacing.practice(arm.split("-")[0],count,perform)


def run(state,parent,folder,binary):
    os.umask(0o077)
    build = journal.fingerprint(binary)
    start,rows = archive(parent,build)
    require(start.get("lesson") and start.get("spacing") and start.get("mislead")==12
            and start["lags"]=={a:int(a[1:]) for a in spacing.ARMS} and len(rows)==240
            and start["layout"] in ("normal","reverse") and set(start["templates"].values()) >= {"a","d"}
            and start["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists(),
            "need the matched E8d recording and isolated guest")
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    checkpoints = {}
    for base in BASES:
        key = base+"-12"
        dest = folder/(key+".nvm")
        shutil.copyfile(parent/(base+".nvm"),dest)
        checkpoints[key] = journal.fingerprint(dest)
        require(checkpoints[key]==start["checkpoints"][base],"changed E8d branch")
    files = ("echo/dose.py","echo/E8e.md","echo/spacing.py","echo/lesson.py","observatory/rig.py",
             "examples/echo.rs","examples/echo/lesson.rs","examples/echo/retina.rs","Cargo.lock")
    meta = dict(seed=start["seed"],layout=start["layout"],lesson=True,spacing=True,dose=True,mislead=12,
                source="demonstration",model=None,digest=None,created=time.time(),
                iso=start["iso"],binary=build,parent_journal=start["hashes"]["journal.jsonl"],
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                blank=start["blank"],templates=start["templates"],checkpoints=checkpoints,units=[],
                lags={arm:int(arm[1:4]) for arm in ARMS})
    record(state,folder,binary,meta,units(),practice)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("parent",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--binary",required=True,type=Path)
    args = parser.parse_args()
    run(args.state.resolve(),args.parent.resolve(),args.folder.resolve(),args.binary.resolve())
