"""H157. Isolate direction, axis and distance contributions to actual H156 currents."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import order_build, order_probe, order_replay, ordered_fields, pattern_probe, tail_motor
from .terminal_audit import PORTS, pixels, ATTENUATE, read


def swap(x):
    require(x.dtype==np.int64 and x.shape[-1]==4096,"unexpected pair array")
    return x.reshape(*x.shape[:-1],16,16,16).swapaxes(-2,-1).reshape(x.shape)


def project(x):
    other = swap(x)
    group = np.arange(4096)//256
    require(ordered_fields.DISTANCES==(4,8,16,24,32,48,64,96),"unknown distance masks")
    return dict(original=x,swapped=other,symmetric=x+other,antisymmetric=x-other,
                right=x*(group<8),down=x*(group>=8),near=x*(group%8<4),far=x*(group%8>=4))


def currents(w,v):
    # With n=96, even products after projecting both operands satisfy
    # 4*4096*96^3*255^2*1024 <= 965192538547814400 < 2^63.
    vf = project(v)
    out = {k:w@u for k,u in vf.items()}
    for key,u in project(w).items():
        require(np.array_equal(out[key],u@v),"asymmetric intervention")
        multiplier = 2 if key in ("symmetric","antisymmetric") else 1
        expected = out["original"] if key=="swapped" else multiplier*out[key]
        require(np.array_equal(u@vf[key],expected),"inconsistent projection")
    for a,b,n in (("right","down",1),("near","far",1),("symmetric","antisymmetric",2)):
        require(np.array_equal(out[a]+out[b],n*out["original"]),"lost contributions")
    return {k:x.tolist() for k,x in out.items()}


def screens(root):
    folder = root/"setup"
    entries = read(folder/"meta.json")["entries"]
    images = {}
    for e in entries:
        rgb = np.frombuffer(pixels(folder,e["image"]).translate(ATTENUATE),np.uint8).reshape(800,1280,3)
        images[e["index"]] = project(order_probe.features(rgb)["ordered"])
    pairs = [(i,i+1)for i in range(20,30,2)]+[(20,22),(21,23)]
    records = []
    for a,b in pairs:
        x,y = images[a],images[b]
        records.append(dict(a=a,b=b,channels={k:int(np.count_nonzero(x[k]!=y[k])) for k in x}))
    require([e["channels"]["original"] for e in records]==
            [e["changes"]["ordered"] for e in read(root/"comparison.json")["receipt"]["results"]],
            "setup changed")
    return records


def measure(root):
    order_build.verify(root)
    meta,rows = order_probe.archive(root,"tests")
    train,_ = order_probe.archive(root,"train")
    require(meta["lessons"]==journal.fingerprint(root/"train/meta.json") and
            meta["comparison"]==journal.fingerprint(root/"comparison.json") and
            len(rows)==360 and len(meta["runs"])==60, "history")
    exe = tail_motor.verified(root.parent/"setup-H144")
    results = []
    for entry in train["runs"]:
        path = root/entry["save"]
        require(journal.fingerprint(path)==entry["after"], "learned state")
        arm = entry["arm"]
        d = order_replay.memory(path)
        require(d.n==96,"unexpected learning duration")
        w = d.n*d.sxz-np.outer(d.sz,d.sx)
        start = tail_motor.header(path,entry["after"])
        modes = {k:[] for k in project(w)}
        for run in meta["runs"]:
            if run["arm"]!=arm:
                continue
            require(run["old"]==entry["save"] and run["before"]==entry["after"], "branch")
            i = run["first"]
            pre = rows[i:i+3]
            r = pre[0]
            cue = r["cue"][0]
            p = PORTS.index(cue)
            require(all(not v["executed"] and v["slot"]==j and v["trial"]==r["trial"]
                        for j,v in enumerate(pre)) and not any(v["sent"] for v in pre[:2]),"feedback")
            values = [currents(w,d.n*order_probe.view(root/"tests",row)["ordered"]-d.sx) for row in pre]
            original = next(iter(pre[2]["sent"]),None)
            reference = {}
            for mode,trials in modes.items():
                readings = [v[mode]for v in values]
                keys,_ = pattern_probe.predictions(pre,readings,start,exe,mode=="original",reference)
                sign = (readings[1][p]<0)!=(values[1]["original"][p]<0)
                trials.append(dict(trial=r["trial"],task=r["task"],cue=cue,keys=keys,
                                   changed=keys[2]!=original,sign=sign,current=readings))
        for mode,trials in modes.items():
            require(len(trials)==20,"test series")
            record = dict(arm=arm,mode=mode,trials=trials,scores=order_probe.score(trials),
                          changed=sum(t["changed"] for t in trials),sign=sum(t["sign"]for t in trials))
            print(arm,mode,record["changed"],record["sign"],record["scores"],flush=True)
            results.append(record)
    require(len(results)==24,"branches")
    return dict(protocol="H157",trials=60,plan=journal.fingerprint(Path(__file__).with_name("H157.md")),
                source=journal.fingerprint(Path(__file__)),tests=journal.fingerprint(root/"tests/meta.json"),
                training=meta["lessons"],setup=meta["comparison"],motor=tail_motor.receipt(exe.parent),
                screens=screens(root),results=results)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive")
    journal.store(args.output,measure(args.archive.resolve()))
