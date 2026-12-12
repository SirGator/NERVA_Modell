"""H158. Delay local readout consistently without delaying impulses or changing exposure."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import local_check, order_build, order_probe, order_replay, ordered_fields, pattern_probe, tail_motor
from .letter_optics import sensor
from .terminal_audit import PORTS


def decompose(d,inputs):
    # First input comes from the actual previous state, then three test frames.
    require(len(inputs)==4 and np.array_equal(inputs[1],inputs[3]),"restored image")
    w = d.n*d.sxz-np.outer(d.sz,d.sx)
    base = [w@(d.n*x-d.sx) for x in inputs]
    change = d.n*(w@(inputs[2]-inputs[1]))
    require(np.array_equal(base[1]+change,base[2]),"reading decomposition")
    v = [x.tolist()for x in base]
    return dict(original=v[1:],delay=v[:3],middle=[v[1],v[1],v[3]]),change


def measure(root):
    order_build.verify(root)
    meta,rows = order_probe.archive(root,"tests")
    train,lessons = order_probe.archive(root,"train")
    require(meta["lessons"]==journal.fingerprint(root/"train/meta.json") and len(rows)==360
            and len(lessons)==288,"history")
    exe = tail_motor.verified(root.parent/"setup-H144")
    results = []
    for entry in train["runs"]:
        path = root/entry["save"]
        arm = entry["arm"]
        start = tail_motor.header(path,entry["after"])
        d = order_replay.memory(path)
        require(d.n==96,"teaching duration")
        _,last,_ = local_check.history(path,start["tick"])
        previous = lessons[entry["first"]+entry["count"]-1]
        require(previous["arm"]==arm and np.array_equal(last,sensor(root/"train",previous).sum(2)),
                "wrong prior image")
        x0 = ordered_fields.encode(ordered_fields.counts(last))
        modes = {k:[] for k in ("original","delay","middle")}
        for run in meta["runs"]:
            if run["arm"]!=arm:
                continue
            require(run["old"]==entry["save"] and run["before"]==entry["after"], "test origin")
            i = run["first"]
            pre = rows[i:i+3]
            cue = pre[0]["cue"][0]
            p = PORTS.index(cue)
            require(all(not r["executed"] and r["slot"]==j for j,r in enumerate(pre)) and
                    not any(r["sent"] for r in pre[:2]),"feedback")
            x = [x0]+[order_probe.view(root/"tests",r)["ordered"] for r in pre]
            values,change = decompose(d,x)
            ref = {}
            for mode,trials in modes.items():
                keys,_ = pattern_probe.predictions(pre,values[mode],start,exe,mode=="original",ref)
                trials.append(dict(trial=pre[0]["trial"],task=pre[0]["task"],cue=cue,keys=keys,
                                   cue_current=[v[p] for v in values[mode]],delta=int(change[p]),
                                   changed=keys[2]!=next(iter(pre[2]["sent"]),None)))
        for mode,trials in modes.items():
            require(len(trials)==20,"branch coverage")
            same = sum(a["delta"]==b["delta"] for a,b in zip(trials[::2],trials[1::2],strict=True))
            switched = sum(t["changed"] for t in trials)
            signs = sum((t["cue_current"][0]<0)!=(t["cue_current"][1]<0) for t in trials)
            scores = order_probe.score(trials)
            print(arm,mode,switched,same,signs,scores,flush=True)
            results.append(dict(arm=arm,mode=mode,trials=trials,changed=switched,
                                equal_contribution=same,signs=signs,scores=scores))
    require(len(results)==9,"incomplete comparison")
    return dict(protocol="H158",plan=journal.fingerprint(Path(__file__).with_name("H158.md")),
                source=journal.fingerprint(Path(__file__)),tests=journal.fingerprint(root/"tests/meta.json"),
                training=meta["lessons"],motor=tail_motor.receipt(exe.parent),results=results)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive")
    journal.store(args.output,measure(args.archive.resolve()))
