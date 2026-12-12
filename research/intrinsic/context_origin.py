"""H150. Change only the expression of the saved local current on the fixed H149 prefix."""
import argparse
from functools import lru_cache
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import context_study as lab, context_replay as replay, dendrite, tail_motor
from .long_audit import checked_lines
from .terminal_audit import PORTS, read


def archive(root,phase):
    folder = root/phase
    audit,meta = (read(folder/f) for f in ("audit.json","meta.json"))
    require(meta["protocol"] == "H149" and meta.get("completed") and audit["replayed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "unsealed input")
    return meta,checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])


def accumulate(root,run,rows):
    actual = replay.memory(root/run["save"])
    altered = dendrite.Dendrites()
    for j,r in enumerate(rows):
        frame = dendrite.sensor(root/"train",r)
        x,_ = dendrite.receptors(frame)
        z = np.asarray(r["net"]["dendritic"]["excitation"],dtype=np.int64)
        if j == 0:
            x0,z0 = x,z
        altered.advance(x,z if j else np.zeros_like(z),True)
    require(actual.n == altered.n == 96 and np.array_equal(actual.sx,altered.sx) and
            np.array_equal(actual.sz-altered.sz,z0) and
            np.array_equal(actual.sxz-altered.sxz,np.outer(z0,x0)), "intervention not isolated")
    return actual,altered,x0,z0


def readouts(first,x):
    actual,altered,x0,z0 = first
    centered = actual.n*x-actual.sx
    term = z0*((actual.n*x0-actual.sx) @ centered)
    values = {}
    for key,d in (("normal",actual),("first_zero",altered)):
        values[key] = d.advance(x,np.zeros_like(z0),False)["current"]
    require(np.array_equal(np.array(values["normal"])-term,values["first_zero"]), "wrong decomposition")
    values["neutral"] = [0]*len(PORTS)
    return values


def run(root):
    lab.build.verify(root)
    lessons,train = archive(root,"train")
    tests,rows = archive(root,"tests")
    exe = tail_motor.verified(root.parent/"setup-H144")
    require(tests["lessons"] == journal.fingerprint(root/"train/meta.json") and
            len(rows)==720 and len(train)==576, "history")
    memories = {r["arm"]:accumulate(root,r,train[r["first"]:r["first"]+96]) for r in lessons["runs"]}
    results,probes = [],[]
    first = lru_cache(maxsize=1)(tail_motor.header)
    for entry in tests["runs"]:
        i,arm = entry["first"],entry["arm"]
        batch = rows[i:i+3]
        require(not any(r["executed"] for r in batch) and not any(r["sent"] for r in batch[:2]),
                "prefix contains feedback")
        start = first(root/entry["old"],entry["before"])
        cue = "".join(batch[0]["cue"])
        task = batch[0]["task"]
        states,keys,signals = {},{},[]
        for r in batch:
            x,_ = dendrite.receptors(dendrite.sensor(root/"tests",r))
            values = readouts(memories[arm],x)
            require(values["normal"] == r["net"]["dendritic"]["current"], "stored current")
            for mode,current in values.items():
                states[mode],ticks,key = dendrite.motor_window(states.get(mode,start),exe,r,current)
                keys.setdefault(mode,[]).append(key)
                if mode == "normal":
                    require(r["net"]["keys"] == ([key] if key else []) and
                            all(tail_motor.m.same_state(t[p],b[p]) for t,b in zip(ticks,r["net"]["bins"],strict=True)
                                for p in t), "reference motor")
            signals.append(values)
        if task in (14,15) and cue in ("b","w"):
            p = PORTS.index(cue)
            v,u = signals[1]["normal"][p],signals[1]["first_zero"][p]
            probes.append(dict(arm=arm,task=task,cue=cue,actual=v,changed=u,flip=(v<0)!=(u<0)))
        results.append(dict(arm=arm,task=task,cue=cue,keys=keys,signals=signals))
    require(len(probes)==24 and len(results)==120, "coverage")
    print("changed signs",[(v["arm"],v["task"],v["cue"]) for v in probes if v["flip"]])
    for arm in lab.ARMS:
        subset = [r for r in results if r["arm"]==arm]
        for mode in ("normal","first_zero","neutral"):
            print(arm,mode,[(a["cue"],a["keys"][mode][2],b["keys"][mode][2])
                  for a,b in zip(subset[::2],subset[1::2],strict=True)],flush=True)
    return dict(records=results,probes=probes,source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H150.md")),
                motor=tail_motor.receipt(exe.parent),lessons=tests["lessons"],
                tests=journal.fingerprint(root/"tests/meta.json"))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "preserve calculation")
    journal.store(args.output,run(args.archive.resolve()))
