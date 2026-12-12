"""E8d. Separate the two visible changes by the same interval for the entire lesson."""
import argparse
from pathlib import Path

from observatory import journal
from .audit import require
from .lesson import TARGET
from .order import record_examples

LAGS = (50,150,300,450,600)
ARMS = tuple(f"{first}{lag}" for lag in LAGS for first in "xy")


def demonstrations(arm):
    require(arm in ARMS,"unregistered spacing")
    return (["x","xx"] if arm[0]=="x" else ["xx","x"])*6


def units():
    for arm in ARMS:
        yield arm,"training","lesson",12,"wrong",arm
        yield arm,"immediate","blind",12,arm,None


def practice(arm,count,perform):
    cues = demonstrations(arm)
    require(len(cues)==count,"changed dose")
    for j,cue in enumerate(cues):
        perform(j,cue,TARGET[cue])


def run(state,parent,folder,binary,original):
    files = ("echo/spacing.py","echo/order.py","echo/E8d.md","examples/echo.rs",
             "examples/echo/lesson.rs","examples/echo/retina.rs","examples/echo/pulses.rs")
    record_examples(state,parent,folder,binary,original,units(),practice,files,spacing=True,
                    lags={arm:int(arm[1:]) for arm in ARMS},parent_binary=journal.fingerprint(original))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("parent",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--binary",required=True,type=Path)
    parser.add_argument("--original",required=True,type=Path)
    args = parser.parse_args()
    run(args.state.resolve(),args.parent.resolve(),args.folder.resolve(),
        args.binary.resolve(),args.original.resolve())
