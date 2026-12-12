"""H156. Replay sealed runs and separately reconstruct sensory, contact and motor histories."""
import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import struct
import time

import numpy as np
from observatory import journal, sensory_audit
from .audit import require
from . import order_study as lab, cue_replay, dendrite, tail_motor, ordered_fields
from . import phase_check, pool_check as optical, terminal_audit as k
from .letter_optics import sensor
from .local_check import history
from .local_pattern import patterns


def memory(path):
    with path.open("rb") as f:
        magic,n = struct.unpack("<8sI",f.read(12))
        require(n < 32*2**20, "header size")
        field = json.loads(f.read(n)).get("dendrite")
    d = dendrite.Dendrites()
    if magic == b"NV135C01":
        require(field is None, "unclean parent")
    else:
        require(magic == lab.build.MAGIC.encode() and set(field) == {"n","sx","sz","sxz"}, "history")
        d.n = field["n"]
        d.sx[:] = field["sx"]
        d.sz[:] = field["sz"]
        d.sxz[:] = np.asarray(field["sxz"]).reshape(d.sxz.shape)
    return d


@lru_cache(maxsize=2)
def source(path,sha,tick):
    magic = b"NV135C01" if tick == lab.build.START else lab.build.MAGIC.encode()
    return (history(path,tick), (*optical.checkpoint(path,sha,magic,tick),None),
            tail_motor.header(path,sha), optical.fanout().ravel().tolist())


def check(root, phase, run, rows):
    old, new = root/run["old"],root/run["save"]
    tick = run["tick"]
    (model, last, start_spikes), initial, motors, fan = source(old,run["before"],tick)
    saved, image, counts = history(new,tick+32*len(rows))
    spikes = start_spikes.copy()
    d, expected = memory(old),memory(new)
    train = phase == "train"
    require(d.n == (0 if train else 96) and expected.n == 96, "learning duration")
    require(np.array_equal(model.w,saved.w), "old visual contacts changed")
    exe = tail_motor.verified(root.parent/"setup-H144")
    images,blocked = {},[]
    masks = [set(np.flatnonzero(w)) for w in model.w]
    prev = run["previous"]
    for r in rows:
        net = r["net"]
        require(prev == r["executed"], "previous motor feedback")
        rgb = sensor(root/phase,r)
        grid = rgb.sum(2,dtype=np.int16)
        gray = sensory_audit.features(rgb,optical.SIDE)["gray"]
        images[r["image"],r["sensor"]] = gray
        copied = k.PORTS.index(prev[0]) if prev else None
        active = patterns(last,grid)
        raw = [len(active)-16*len(mask.symmetric_difference(active)) for mask in masks]
        drive = [v-128*int(p == copied) for p,v in enumerate(raw)]
        fired = [p for p,v in enumerate(drive) if v >= 8]
        if copied is not None and drive[copied] < 8 <= raw[copied]:
            blocked.append(r["i"])
        require(net["local"] == dict(active=active,drive=drive,fired=fired,coupled=True,
                contacts=sum(map(len,masks)),up=0,down=0,formed=0,removed=0), "pattern or inhibition")
        for p in fired:
            spikes[p] += 1
        z = np.array([len(mask.intersection(active)) for mask in masks],dtype=np.int64)
        obs = d.advance(ordered_fields.encode(ordered_fields.counts(grid)),z,train)
        require(net["dendritic"] == obs, "excitatory count, local update or readout")
        motors,ticks,key = dendrite.motor_window(motors,exe,r,obs["current"])
        require(net["keys"] == ([key] if key else []) and
                all(tail_motor.m.same_state(t[p],b[p]) for t,b in zip(ticks,net["bins"],strict=True)
                    for p in t), "motor mismatch")
        prev,last = r["sent"],grid
    require(d.n == expected.n and all(np.array_equal(getattr(d,p),getattr(expected,p))
            for p in ("sx","sz","sxz")), "dendritic counters")
    require(tail_motor.m.same_state(motors,tail_motor.header(new,run["after"])), "motor endpoint")
    require(np.array_equal(image,last) and prev == run["pending"] and counts == spikes, "local endpoint")
    final = optical.checkpoint(new,run["after"],lab.build.MAGIC.encode(),tick+32*len(rows))
    audit = phase_check.sensory("poisson",rows,tick,initial,(*final,None),lambda a,b:images[a,b],fan)
    contacts = int(np.count_nonzero(d.n*d.sxz-np.outer(d.sz,d.sx)))
    return dict(blocked=blocked,contacts=contacts,counts=counts,**audit)


def identity(run,rows,mode):
    return dict(mode=mode,history=cue_replay.identity(run,rows),after=run["after"],
                source=journal.fingerprint(Path(__file__)),
                fields=journal.fingerprint(Path(ordered_fields.__file__)))


def collect(root,dest,phase,mode,follow):
    study = lab.build.verify(root)
    folder = root/phase
    require(not dest.resolve().is_relative_to(root.resolve()), "private receipt target")
    dest.mkdir(exist_ok=True,parents=True)
    first = 0
    with (folder/"journal.jsonl").open() as stream:
        for i,(arm,part,seq) in enumerate(lab.schedule(phase)):
            while True:
                meta = k.read(folder/"meta.json")
                require(meta["study"] == journal.fingerprint(root/"study.json")
                        and (meta["protocol"],meta["role"]) == ("H156",phase), "manifest")
                if len(meta["runs"]) > i:
                    break
                require(follow and not meta.get("completed"), "missing batch")
                time.sleep(2)
            run = meta["runs"][i]
            require((run["first"],run["arm"],run["part"],run["count"]) ==
                    (first,arm,part,lab.SLOTS*len(seq)), "unexpected run")
            rows = [json.loads(stream.readline()) for _ in range(run["count"])]
            require(all(r["i"]==first+j for j,r in enumerate(rows)), "sequence")
            out = dest/f"{i}.json"
            info = identity(run,rows,mode)
            if out.exists():
                require(k.read(out)["identity"] == info, "changed run")
            else:
                if mode == "replay":
                    receipt = dict(peak=k.replay(root,phase,study,dict(runs=[run]),[None]*first+rows))
                else:
                    receipt = check(root,phase,run,rows)
                journal.store(out,dict(identity=info,**receipt))
            first += len(rows)
            print(phase,mode,i,first,flush=True)


def receipts(dest,runs,rows,mode):
    reports = []
    for i,run in enumerate(runs):
        first = run["first"]
        report = k.read(dest/f"{i}.json")
        require(report.pop("identity") == identity(run,rows[first:first+run["count"]],mode), "invalid receipt")
        reports.append(report)
    return reports


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("dest",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    cli.add_argument("mode",choices=("replay","independent"))
    cli.add_argument("--follow",action="store_true")
    args = cli.parse_args()
    collect(args.archive.resolve(),args.dest.resolve(),args.phase,args.mode,args.follow)
