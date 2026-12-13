"""H189. Which part of the H188 consolidation term changes the first choice?

Exploratory paired ablation. The comparison uses both requests offline, and is
never available to a learner. All other inputs match the recorded first choice.
"""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import confirmation_replay as exp, terminal_audit as k


def split(extra, a, b):
    """Split only the addition. Zero versus nonzero belongs to the unequal group."""
    require(a.shape == b.shape == extra.shape[1:] and a.ndim == 1
            and all(np.isin(v,(-1,0,1)).all() for v in (a,b)), "readout signs")
    shared = extra @ np.where(a == b, a, 0)
    left,right = extra @ a, extra @ b
    u,v = left-shared,right-shared
    require(np.array_equal(u-v,left-right),"pair difference")
    return shared,u,v


def evaluate(start, exe, rows, directions, coeff, shared, different):
    """Use the full trace in slots zero and two for both partial ablations."""
    base,trace = coeff["base"],coeff["trace0"]
    data = [exp.motor.inputs(r) for r in rows[:3]]
    port, = data[1]["net"]["local"]["fired"]
    trial = {}
    for mode in ("base","trace0","shared","different"):
        state = start
        for i,(frame,s) in enumerate(zip(data,directions,strict=True)):
            values = (base if mode == "base" else trace) @ s
            if i == 1:
                if mode == "shared":
                    values = base @ s + shared
                elif mode == "different":
                    values = base @ s + different
                shown = int(values[port])
            state,_,choice = exp.motor.dendrite.motor_window(state,exe,frame,values.tolist())
        trial[mode] = dict(current=shown,first=choice)
    return trial


def measure(root, ref):
    source = k.read(ref)
    study = exp.lab.verify(root)
    require(source["protocol"] == "H188" and source["archive"] == "H186"
            and source["sources"]["confirmation_replay.py"] == journal.fingerprint(Path(exp.__file__))
            and source["sources"]["confirmation.py"] == journal.fingerprint(Path(exp.rule.__file__))
            and all(journal.fingerprint(root/f) == sha for f,sha in source["inputs"].items()),
            "H188 source or archive")
    training,records = exp.records(root,"train",study)
    tests,rows = exp.records(root,"tests",study)
    exe = exp.tail_motor.verified(root.parent/"setup-H144")
    output = []
    for arm,run in zip(exp.lab.ARMS,training,strict=True):
        j = run["first"]
        (d,previous,weights),events = exp.train(root,run,records[j:j+48])
        require(run["arm"] == arm and events == source["training"][arm], "training reconstruction")
        extra = weights["trace0"]-weights["base"]
        start = exp.tail_motor.header(root/run["save"],run["after"])
        for j in range(0,len(tests),2):
            pair = tests[j:j+2]
            if pair[0]["arm"] != arm:
                continue
            batch = [rows[6*i:6*i+6] for i in (j,j+1)]
            for t,seq in zip(pair,batch,strict=True):
                require(t["arm"] == arm and t["before"] == run["after"] and
                        all(not r["sent"] for r in seq[:2]), "initial history")
            a,b = (seq[0] for seq in batch)
            require(a["cue"] == b["cue"] and (a["task"] ^ 1) == b["task"],"opposite requests")
            def signs(seq):
                inputs = [previous]+[exp.feature(root/"tests",r["image"],r["sensor"]) for r in seq[:2]]
                return [np.sign(d.n*x-d.sx) for x in inputs]
            left,right = map(signs,batch)
            shared,u,v = split(extra,left[1],right[1])
            for seq,s,other in zip(batch,(left,right),(u,v),strict=True):
                values = evaluate(start,exe,seq,s,weights,shared,other)
                r = seq[0]
                record = source["results"][r["trial"]]
                for mode in ("base","trace0"):
                    path = record["paths"][mode]
                    require(values[mode] == dict(current=path["currents"][1],first=path["actions"][2]),
                            "H188 replay")
                port, = seq[1]["net"]["local"]["fired"]
                output.append(dict(trial=r["trial"],arm=arm,task=r["task"],cue=r["cue"][0],
                                   shared=int(shared[port]),different=int(other[port]),
                                   same_contacts=exp.count((left[1]==right[1]) & (left[1]!=0) & (extra[port]!=0)),
                                   different_contacts=exp.count((left[1]!=right[1]) & (extra[port]!=0)),
                                   outcomes=values))
    require([r["trial"] for r in output] == list(range(48)),"trial coverage")
    summary = {}
    for mode in ("base","trace0","shared","different"):
        def first(r,key=mode):
            return r["outcomes"][key]["first"]
        summary[mode] = dict(correct=sum(first(r)==(r["cue"] if r["task"]%2 == 0 else None) for r in output),
                             changed=sum(first(r)!=first(r,"base") for r in output),
                             matches_trace=sum(first(r)==first(r,"trace0") for r in output))
    return dict(protocol="H189",reference=journal.fingerprint(ref),source=journal.fingerprint(Path(__file__)),
                summary=summary,results=output)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("reference",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.resolve().is_relative_to(args.archive.resolve()), "private output")
    result = measure(args.archive.resolve(),args.reference)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x") as stream:
        stream.write(journal.compact(result))
    print(result["summary"],journal.fingerprint(args.output))
