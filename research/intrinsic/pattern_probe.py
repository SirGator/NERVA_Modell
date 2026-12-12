"""H153. Change only local expression on recorded H152 motor prefixes, without guest access."""
import argparse
from functools import lru_cache
import math
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import context_origin, context_replay, dendrite, layout_study, pattern_counts, tail_motor
from .long_audit import checked_lines
from .terminal_audit import read

MODES = ("brightness","count","root")


def encode(hist,mode):
    require(hist.shape==(512,) and hist.dtype==np.int64 and hist.min()>=0 and hist.sum()==1024000,
            "pattern counts")
    require(mode in MODES[1:], "unknown coding")
    x = np.zeros(dendrite.G,dtype=np.int64)
    values = hist if mode=="count" else [math.isqrt(16*int(n)) for n in hist]
    x[:512] = np.minimum(values,255)
    return x


@lru_cache(maxsize=80)
def inputs(folder,image,sensor):
    grid,gray = dendrite.receptors(dendrite.sensor(folder,dict(image=image,sensor=sensor)))
    hist = pattern_counts.counts(gray)
    return dict(brightness=grid, count=encode(hist,"count"),root=encode(hist,"root"))


def view(folder,r):
    return inputs(folder,r["image"],r["sensor"])


class Reader:
    def __init__(self,x,z):
        self.d = dendrite.Dendrites()
        for v,w in zip(x,z,strict=True):
            self.d.advance(v,w,True)
        # Second, batch calculation in the temporal domain, varying channels only.
        self.use = x.min(axis=0)!=x.max(axis=0)
        self.n,self.sx = len(x), x[:,self.use].sum(0)
        self.centered = self.n*x[:,self.use]-self.sx
        self.activity = z.T

    def current(self,x):
        d = self.d
        value = d.advance(x,np.zeros(dendrite.K,dtype=np.int64),False)["current"]
        direct = self.activity @ (self.centered @ (self.n*x[self.use]-self.sx))
        require(direct.tolist()==value,"time and contact decomposition differ")
        return value


def lessons(root):
    meta,rows = context_origin.archive(root,"train")
    require(tuple(r["arm"] for r in meta["runs"])==layout_study.old.ARMS, "teaching arms")
    readers = {}
    for entry in meta["runs"]:
        batch = rows[entry["first"]:entry["first"]+entry["count"]]
        z = np.array([r["net"]["dendritic"]["excitation"] for r in batch],dtype=np.int64)
        require(z.shape==(96,29),"lesson size")
        history = [view(root/"train",r) for r in batch]
        require(journal.fingerprint(root/entry["save"])==entry["after"], "lesson checkpoint")
        original = context_replay.memory(root/entry["save"])
        for mode in MODES:
            reader = Reader(np.stack([v[mode] for v in history]),z)
            if mode=="brightness":
                require(original.n==reader.d.n and all(np.array_equal(getattr(reader.d,k),getattr(original,k))
                        for k in ("sx","sz","sxz")), "original counters")
            readers[entry["arm"],mode] = reader
    require(len(readers)==18,"training branches")
    return readers


def predictions(batch,values,initial,exe,original,reference):
    state = initial
    keys = []
    for j,(r,current) in enumerate(zip(batch,values,strict=True)):
        if j==2:
            if original:
                reference[r["trial"]] = state
            # Intervention limited to the first free window, from the exact H152
            # motor state. Separately test substituting the entire prefix.
            _,_,single = dendrite.motor_window(reference[r["trial"]],exe,r,current)
        state,ticks,key = dendrite.motor_window(state,exe,r,current)
        keys.append(key)
        if original:
            require(r["net"]["dendritic"]["current"]==current and
                    r["net"]["keys"]==([key] if key else []) and
                    all(tail_motor.m.same_state(t[k],b[k]) for t,b in zip(ticks,r["net"]["bins"],strict=True)
                        for k in t), "baseline currents or motors")
    return keys,single


def summarize(rows,field="keys"):
    a = [r[field][2] for r in rows]
    require(len(a)==48, "extent")
    scores = []
    for i in range(0,48,12):
        part = rows[i:i+12]
        good = [l[field][2]==l["cue"] and r[field][2] is None
                for l,r in zip(part[::2],part[1::2],strict=True)]
        reverse = [l[field][2] is None and r[field][2]==r["cue"]
                   for l,r in zip(part[::2],part[1::2],strict=True)]
        scores.append(dict(layout=part[0]["layout"],joint=good,reverse=reverse,
                           equal=sum(x==y for x,y in zip(a[i:i+12:2],a[i+1:i+12:2],strict=True))))
    flips = [sum(a[i+j]!=a[i+12+j] for j in range(12)) for i in (0,24)]
    return dict(scores=scores,flips=flips)


def run(root):
    source = root.parent/"H149"
    study = layout_study.verify(root)
    folder = root/"tests"
    meta,record = (read(folder/f) for f in ("meta.json","audit.json"))
    require(meta.get("completed") and meta["study"]==journal.fingerprint(root/"study.json")
            and record["replayed"] and record["manifest_sha256"]==journal.fingerprint(folder/"meta.json"),
            "source archive")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==288,"test size")
    readers = lessons(source)
    initial = tail_motor.header(root/"start.nvm",study["parent"]["sha256"])
    exe = tail_motor.verified(root.parent/"setup-H144")
    results,reference = [],{}
    require(next(iter(readers))==("matched-ABBA","brightness"),"baseline must run first")
    for (arm,mode),reader in readers.items():
        trials = []
        for layout,part,i,task,cue in layout_study.schedule():
            batch = rows[i*6:i*6+3]
            require(all(r["arm"]==layout and r["task"]==task and r["cue"]==cue and not r["executed"]
                        for r in batch) and not any(r["sent"] for r in batch[:2]),"feedback or layout")
            values = [reader.current(view(folder,r)[mode]) for r in batch]
            keys,single = predictions(batch,values,initial,exe,
                                      arm=="matched-ABBA" and mode=="brightness",reference)
            preview = [next(iter(r["net"]["keys"]),None) for r in batch[:2]]
            trials.append(dict(layout=layout,trial=i,part=part,task=task,cue=cue[0],keys=keys,single=preview+[single],values=values))
        summary = summarize(trials,"single")
        prefix = summarize(trials)
        different = sum(r["keys"][2]!=r["single"][2] for r in trials)
        print(arm,mode,summary["flips"],[sum(v["joint"]) for v in summary["scores"]],
              [sum(v["reverse"]) for v in summary["scores"]],different,flush=True)
        results.append(dict(arm=arm,mode=mode,changing=int(reader.use.sum()),trials=trials,prefix=prefix,different=different,**summary))
    return dict(protocol="H153",source=journal.fingerprint(Path(__file__)),
                counts=journal.fingerprint(Path(pattern_counts.__file__)),motor=tail_motor.receipt(exe.parent),
                plan=journal.fingerprint(Path(__file__).with_name("H153.md")),
                training=study["training"],tests=record["manifest_sha256"],results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "preserve calculation")
    journal.store(args.output,run(args.archive.resolve()))
