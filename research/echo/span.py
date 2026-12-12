"""E14. First teaching after free exploration, with a fixed or error-dependent example."""
import argparse
from functools import partial
import json
import os
from pathlib import Path
import random
import time

from observatory import journal
from observatory.live import versions
from . import grid, grid_audit, lesson
from .audit import require
from .run import ROOT
from .transfer_audit import archive

TRAIN = grid.TRAIN
FRESH = tuple(item for a,b in zip("eimw","imwe",strict=True)
              for item in (a+"  "," "+a+" ","  "+a,a+a+" ",a+" "+a," "+a+a,
                           a+b+" ",a+" "+b," "+a+b))
DISPLAYS = grid.DISPLAYS[:8]+TRAIN+FRESH+grid.FRESH
ARMS = tuple("DLHNF")
GUEST = (65536,101)
BUDGET = 2*len(TRAIN)
LAGS = dict(D=300,L=600,H=None,N=None,F=None)


def expected(cue):
    """External scoring only. No test item appears in the presentation policy."""
    if cue in FRESH:
        return "a" if len(cue.strip())==1 else "d"
    require(cue is None or cue in DISPLAYS,"unknown E14 display")
    return grid.expected(cue)


def probes(seed):
    return random.Random(seed).sample(DISPLAYS,len(DISPLAYS))


def units():
    yield "base","calibration","free",32,None,"base"
    yield "B","baseline","blind",80,"base",None
    for arm in ARMS:
        stage,phase = ("practice","free") if arm=="F" else ("training","lesson")
        yield arm,stage,phase,BUDGET,"base",arm
        yield arm,"immediate","blind",80,arm,None


def practice(arm,count,perform):
    """Only H consults the first physical answer, one full pass before returning to that cue."""
    require(arm in ARMS[:-1] and type(count) is int and count==BUDGET,"unknown lesson")
    first = {}
    for j,cue in enumerate(TRAIN*2):
        show = arm in ("D","L") or (arm=="H" and cue in first and first[cue]!=grid.target(cue))
        visible = perform(j,cue,grid.target(cue) if show else None,None)
        require(visible in (None,"a","d"),"unknown visible response")
        first.setdefault(cue,visible)


class Screen(grid.Screen):
    displays = DISPLAYS
    fresh = FRESH

    def write_cue(self,cue):
        require(cue in self.displays,"unregistered task")
        for ch in cue:
            self.device.tap(["spc" if ch==" " else ch],"extern",.025)
        time.sleep(.105)
        self.display = cue

    def grab(self,field):
        if self.display in self.references:
            return super().grab(field)
        require(field=="cue" and self.display in self.fresh,"unregistered new screen")
        samples = []
        for i in range(3):
            if i:
                time.sleep(.075)
            path,at,key = lesson.Screen.grab(self,field)
            samples.append([at,key])
        with (self.folder/"stable.jsonl").open("a") as log:
            print(journal.compact(dict(cue=self.display,samples=samples)),file=log)
        require(all(k==key for _,k in samples) and key not in self.references.values(),
                f"unstable or ambiguous display {self.display!r}")
        self.references[self.display] = key
        return path,at,key


def references(lab,meta):
    """Use prior pixels only for settling the guest. The neural network starts empty."""
    report = json.loads((lab/"13"/f'audit-{meta["seed"]}.json').read_text())
    require(report["journal"]==meta["reference_journal"] and
            report["binary"]==journal.fingerprint(lab/"09/echo-stop"),"different E13 reference")
    labels = {"",*DISPLAYS[:8],*TRAIN,*grid.FRESH,*(c+grid.target(c) for c in TRAIN)}
    known = {s:report["pixels"]["displays"][s] for s in labels}
    require(len(set(known.values()))==57,"missing E13 display")
    return known


def run(state,lab,name):
    os.umask(0o077)
    binary = lab/"14/echo-span"
    old,rows = archive(lab/"13"/name,journal.fingerprint(lab/"09/echo-stop"))
    grid_audit.schedule(old,rows)
    require(name==f'{old["seed"]}-{old["layout"]}' and old["iso"]==(state/"iso.sha256").read_text().split()[0]
            and (state/"machine.qcow2").is_file() and not (state/"classroom.sha256").exists()
            and not (state/"explore.sha256").exists(),"need matched E13 guest")
    files = ("echo/span.py","echo/E14.md","echo/grid.py","echo/repeat.py","echo/lesson.py",
             "observatory/rig.py","examples/echo.rs","examples/echo/width.rs","examples/echo/lesson.rs",
             "Cargo.lock")
    meta = dict(seed=old["seed"],layout=old["layout"],iso=old["iso"],hidden=GUEST[0],wiring=GUEST[1],
                lesson=True,span=True,field=True,settled=True,spacing=True,lags=LAGS,
                source="environment",model=None,digest=None,created=time.time(),
                binary=journal.fingerprint(binary),reference_journal=old["hashes"]["journal.jsonl"],
                revisions=versions(),sources={k:journal.fingerprint(ROOT/k) for k in files},
                units=[],checkpoints={})
    screen = partial(Screen,references=references(lab,meta))
    folder = lab/"14"/name
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    lesson.record(state,folder,binary,meta,units(),practice,screen_type=screen,
                  probes=probes,expected=expected,hold_free=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    run(args.state.resolve(),args.lab.resolve(),args.name)
