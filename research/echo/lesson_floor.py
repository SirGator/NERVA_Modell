"""E8 sensitivity analysis. Repeat the full recorded stimuli with a tiny exploration floor."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .lesson import process
from .lesson_score import Replay, summarize

FLOOR = 1e-18


def replay(recording,binary,work,control):
    changes = {phase:[] for phase in ("free","lesson","blind")}
    tests = []
    i = 0
    residual = []
    for arm,stage,phase,n,parent,child in recording.schedule:
        inputs = recording.rows[i:i+n]
        start = work/(parent+".nvm") if parent else recording.seed
        end = work/(child+".nvm") if child else None
        mode = "floor" if phase=="free" and not control else phase
        replies = []
        with process(binary,start,mode,end) as (decide,observe,_):
            for row in inputs:
                keys = [row[k] for k in ("before","after","stimulus","demonstration")]
                first = decide(*(recording.files[k] for k in keys))
                port = first["choice"]
                sent = recording.table[port] if port is not None else None
                net = observe(recording.files[recording.templates[sent]])
                require(net["choice"]==port, "changed choice")
                if control:
                    require(net==row["net"] and first["noise"]==row.get("noise"),"control mismatch")
                if phase=="free":
                    arrivals = first["noise"]["arrivals"]
                    require(arrivals==row["noise"]["arrivals"],"different background")
                    peak = max(net["drive"])
                    require((peak > FLOOR)==bool(arrivals),"threshold did not separate the events")
                    if not arrivals and row["sent"] is not None:
                        residual.append(dict(i=i,peak=max(row["net"]["drive"]),arm=arm,stage=stage))
                    if not control and not arrivals:
                        require(port is None,"residual still drove a choice")
                if sent!=row["sent"]:
                    changes[phase].append(dict(i=i,arm=arm,stage=stage,cue=row["cue"],
                                               original=row["sent"],new=sent))
                replies.append(sent)
                i += 1
        if control and child:
            require(journal.fingerprint(end)==recording.meta["checkpoints"][child],"wrong control state")
        if phase=="blind":
            tests.append(dict(arm=arm,stage=stage,**summarize(recording.order,replies)))
    return dict(changes=changes,residual=residual,tests=tests)


def experiment(folder,original,binary):
    with TemporaryDirectory() as work:
        root = Path(work)
        rec = Replay(original,folder,root)
        for directory in ("control","floor"):
            (root/directory).mkdir()
        control = replay(rec,binary,root/"control",True)
        floor = replay(rec,binary,root/"floor",False)
        require(not any(control["changes"].values()) and control["residual"]==floor["residual"],
                "inconsistent control")
        return dict(seed=rec.seed,mislead=rec.meta.get("mislead",4),binary=journal.fingerprint(binary),
                    journal=rec.meta["hashes"]["journal.jsonl"],threshold=FLOOR,control=True,**floor)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--original",required=True,type=Path)
    parser.add_argument("--binary",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    result = experiment(args.folder,args.original,args.binary)
    with args.out.open("x") as stream:
        print(journal.compact(result),file=stream)
    print(result["seed"],result["mislead"],{k:len(l) for k,l in result["changes"].items()})
