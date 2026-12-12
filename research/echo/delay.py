"""E9d. Give an early visible marker time to clear before showing the task."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import journal
from observatory.live import versions
from . import field, marker, marker_audit, mixed
from .audit import require
from .lesson import record
from .run import ROOT
from .transfer_audit import archive

LEADS = (300,700,999,1000,1200,3000)
LIVE = 1200


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"09/echo-delay"
    parent = lab/"09/marker"/name
    old,rows = archive(parent,journal.fingerprint(lab/"09/echo-field"))
    marker_audit.schedule(old,rows)
    require(not old.get("delay") and old["hidden"]==field.HIDDEN and old["wiring"]==field.WIRING
            and name==f'{old["seed"]}-{old["layout"]}' and old["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists()
            and not (state/"explore.sha256").exists(),"need matched E9c recording and isolated guest")
    initial = journal.fingerprint(parent/"x0.nvm")
    require(initial==old["checkpoints"]["x0"],"changed E9c initial state")
    files = ("echo/delay.py","echo/E9d.md","echo/marker.py","echo/field.py","echo/mixed.py",
             "echo/lesson.py","echo/cursor.py","echo/tutor.py","observatory/rig.py","examples/echo.rs",
             "examples/echo/lesson.rs","examples/echo/retina.rs","examples/echo/width.rs","Cargo.lock")
    inherited = ("seed","layout","hidden","wiring","blank","templates","parent_journal","iso")
    meta = dict({k:old[k] for k in inherited},lesson=True,spacing=False,field=True,marker=True,
                delay=True,lead=LIVE,source="environment",model=None,digest=None,created=time.time(),
                binary=journal.fingerprint(binary),reference_journal=old["hashes"]["journal.jsonl"],
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                units=[],checkpoints={"x0":initial})
    folder = lab/"09/delay"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    shutil.copyfile(parent/"x0.nvm",folder/"x0.nvm")
    record(state,folder,binary,meta,marker.units(),marker.practice,screen_type=mixed.MixedScreen,
           probes=mixed.probes,expected=mixed.expected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
