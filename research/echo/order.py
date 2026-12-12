"""E8c. Counterbalance order while preserving the number and content of examples."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import journal
from observatory.live import versions
from .audit import require
from .lesson import TARGET, record
from .run import ROOT
from .transfer_audit import archive

ARMS = tuple(first+str(n) for n in (1,2,3,6) for first in "xy")


def demonstrations(arm):
    require(arm in ARMS,"unregistered order")
    n = int(arm[1])
    pair = ("x","xx") if arm[0]=="x" else ("xx","x")
    return [pair[(i//n)%2] for i in range(12)]


def units():
    for arm in ARMS:
        yield arm,"training","lesson",12,"wrong",arm
        yield arm,"immediate","blind",12,arm,None


def practice(arm,count,perform):
    cues = demonstrations(arm)
    require(len(cues)==count,"changed dose")
    for j,cue in enumerate(cues):
        perform(j,cue,TARGET[cue])


def run(state,parent,folder,binary):
    record_examples(state,parent,folder,binary,binary,units(),practice,
                    ("echo/order.py","echo/E8c.md"),order=True)


def record_examples(state,parent,folder,binary,original,schedule,present,sources,**protocol):
    os.umask(0o077)
    build = journal.fingerprint(binary)
    start,rows = archive(parent,journal.fingerprint(original))
    require(start.get("lesson") and start.get("mislead")==12 and len(rows)==544
            and start["layout"] in ("normal","reverse") and set(start["templates"].values()) >= {"a","d"}
            and start["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists(),
            "need the matched E8b recording and isolated guest")
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    shutil.copyfile(parent/"wrong.nvm",folder/"wrong.nvm")
    wrong = journal.fingerprint(folder/"wrong.nvm")
    require(wrong==start["checkpoints"]["wrong"],"initial checkpoint changed")
    files = (*sources,"echo/lesson.py","observatory/rig.py","Cargo.lock")
    meta = dict(seed=start["seed"],layout=start["layout"],lesson=True,mislead=12,
                source="demonstration",model=None,digest=None,created=time.time(),
                iso=start["iso"],binary=build,parent_journal=start["hashes"]["journal.jsonl"],
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                blank=start["blank"],templates=start["templates"],checkpoints={"wrong":wrong},units=[],**protocol)
    record(state,folder,binary,meta,schedule,present)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("parent",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--binary",required=True,type=Path)
    args = parser.parse_args()
    run(args.state.resolve(),args.parent.resolve(),args.folder.resolve(),args.binary.resolve())
