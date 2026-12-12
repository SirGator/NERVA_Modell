"""E9b. Fixed nested sensory projections from birth. Only full screens reach the learner."""
import argparse
import os
from pathlib import Path
import time

from observatory import journal
from observatory.live import versions
from . import mixed, spacing
from .audit import require
from .lesson import alternate, example_for, record
from .run import ROOT
from .transfer_audit import archive

HIDDEN = 16384
WIRING = 91
WIDTHS = (0,256,1024,4096,HIDDEN)
SEEDS = (91,92,93)
ARMS = ("base","wrong","x0","x5","x12","y0","y5","y12")
LAGS = {"wrong":300,**dict.fromkeys(ARMS[2:],450)}


def units():
    yield "base","calibration","free",32,None,"base"
    yield "wrong","mislead","lesson",12,"base","wrong"
    for first in "xy":
        parent = first+"0"
        yield parent,"training","lesson",24,"wrong",parent
        for n in ("5","12"):
            arm = first+n
            yield arm,"training","lesson",len(mixed.demonstrations(arm)),parent,arm
            yield arm,"immediate","blind",len(mixed.DISPLAYS),arm,None
            parent = arm


def demonstrations(arm,layout):
    require(arm in LAGS and layout in ("normal","reverse"),"unregistered exercise")
    if arm=="wrong":
        cues = [alternate("wrong",int(layout=="reverse"),j) for j in range(12)]
        return [(c,example_for("wrong",c,j,None)) for j,c in enumerate(cues)]
    cues = (spacing.demonstrations(arm[0]+"450")*2 if arm.endswith("0")
            else mixed.demonstrations(arm))
    return [(c,mixed.expected(c)) for c in cues]


def expected(cue):
    return None if cue is None else mixed.expected(cue)


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"09/echo-field"
    baseline,rows = archive(lab/"09"/name,journal.fingerprint(lab/"08/echo-space"))
    calibration,old = archive(lab/"08/long"/name,journal.fingerprint(lab/"08/echo"))
    require(baseline.get("mixed") is True and len(rows)==272 and len(old)==544
            and all(baseline[k]==calibration[k] for k in ("iso","seed","layout","blank","templates"))
            and baseline["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists(),
            "need matched calibration and mixed recording")
    folder = lab/"09/field"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    files = ("echo/field.py","echo/E9b.md","echo/lesson.py","echo/mixed.py","echo/spacing.py",
             "echo/counter.py","echo/cursor.py","observatory/rig.py","examples/echo.rs",
             "examples/echo/width.rs","examples/echo/lesson.rs","examples/echo/retina.rs","Cargo.lock")
    meta = dict(seed=baseline["seed"],layout=baseline["layout"],lesson=True,spacing=True,field=True,
                hidden=HIDDEN,wiring=WIRING,source="demonstration",model=None,digest=None,
                created=time.time(),iso=baseline["iso"],binary=journal.fingerprint(binary),
                parent_journal=baseline["hashes"]["journal.jsonl"],
                calibration_journal=calibration["hashes"]["journal.jsonl"],lags=LAGS,
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                units=[],checkpoints={})
    def practice(arm,count,perform):
        sequence = demonstrations(arm,meta["layout"])
        require(len(sequence)==count,"changed dose")
        for j,(cue,example) in enumerate(sequence):
            perform(j,cue,example)
    record(state,folder,binary,meta,units(),practice,screen_type=mixed.MixedScreen,
           probes=mixed.probes,expected=expected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
