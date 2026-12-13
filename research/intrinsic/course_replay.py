"""H176. Recompute closed runs, including optics and local response, while recording others."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import time

import numpy as np
from .audit import require
from observatory import journal
from . import panel_study as lab, panel_memory, terminal_audit as k, variety_path as path
from . import order_replay, repeat_lesson as course, phase_check, tail_motor
from . import pool_check as optical
from .learning_lag import coefficient
from .local_check import history
from .local_pattern import patterns


def read(d,x,z,binary):
    """Evaluate the pre-update local contributions for either reader."""
    require(binary in ("balanced","signed","hold"), "reader")
    y = d.n*x-d.sx
    c = coefficient(d)
    terms = c*(np.sign(y) if binary == "signed" else y)
    obs = panel_memory.advance(d,x,z,binary == "balanced")
    if binary != "signed":
        require(terms.sum(1).tolist() == obs["current"], "linear check")
    obs["current"] = terms.sum(1).tolist()
    return obs,terms


def independent(root,phase,run,rows,exe):
    old,new = root/run["old"],root/run["save"]
    tick,arm = run["tick"],run["arm"]
    (model,last,spikes),initial,motors,fan = order_replay.source(old,run["before"],tick)
    saved,final_grid,counts = history(new,tick+32*len(rows))
    spikes = spikes.copy()
    d,expected = order_replay.memory(old),order_replay.memory(new)
    require(d.n == (192+48*(len(arm)-1) if phase=="train" else 288)
            and expected.n == (192+48*len(arm))
            and np.array_equal(model.w,saved.w), "wrong learning interval")
    x = course.image(last)
    prev = run["previous"]
    masks = [set(np.flatnonzero(w)) for w in model.w]
    used = np.zeros_like(model.w,dtype=bool)
    effective = np.zeros_like(d.sxz,dtype=bool)
    hits = events = 0
    for r in rows:
        net = r["net"]
        require(prev == r["executed"], "previous motor feedback")
        grid,_,present = path.image(root/phase,r["image"],r["sensor"])
        active = patterns(last,grid)
        raw = [len(active)-16*len(mask.symmetric_difference(active)) for mask in masks]
        drive = [v-128*int(prev == [k.PORTS[p]]) for p,v in enumerate(raw)]
        fired = [p for p,v in enumerate(drive) if v >= 8]
        require(net["local"] == dict(active=active,drive=drive,fired=fired,coupled=True,
                contacts=sum(map(len,masks)),up=0,down=0,formed=0,removed=0), "pattern or inhibition")
        for p in fired:
            spikes[p] += 1
        z = np.array([len(mask.intersection(active)) for mask in masks],dtype=np.int64)
        used[:,active] |= model.w[:,active] > 0
        hits += int(z.sum())
        obs,terms = read(d,x,z,run["binary"])
        effective |= terms != 0
        events += path.nz(terms)
        require(net["dendritic"] == obs, "excitatory count, local update or readout")
        motors,_,_ = course.passive_motor.step(motors,exe,r,obs["current"],True)
        prev,last,x = r["sent"],grid,present
    require(course.same(d,expected) and tail_motor.m.same_state(motors,tail_motor.header(new,run["after"])),
            "learned or motor endpoint")
    require(np.array_equal(final_grid,last) and prev == run["pending"] and counts == spikes, "local endpoint")
    final = optical.checkpoint(new,run["after"],lab.lab.build.MAGIC.encode(),tick+32*len(rows))
    trace = phase_check.sensory("poisson",rows,tick,initial,(*final,None),
                               lambda a,b:path.image(root/phase,a,b)[1],fan)
    return dict(observations=d.n, local_available=path.nz(model.w), local_used=path.nz(used), local_events=hits,
                slots=d.sxz.size, nonzero_final=path.nz(coefficient(d)), contributing=path.nz(effective),
                contributions=events, **trace)


def identity(study,run,rows):
    raw = journal.compact([study,run,rows]).encode()
    return dict(sha256=sha256(raw).hexdigest(),source=journal.fingerprint(Path(__file__)),
                memory=journal.fingerprint(Path(panel_memory.__file__)),
                optics=journal.fingerprint(Path(path.__file__)),replay=journal.fingerprint(Path(k.__file__)))


def collect(root,phase,dest,follow):
    require(not dest.resolve().is_relative_to(root.resolve()), "private receipt directory")
    folder = root/phase
    study = lab.verify(root)
    exe = tail_motor.verified(root.parent/"setup-H144")
    dest.mkdir(exist_ok=True)
    for i,(arm,part,episodes) in enumerate(lab.runs(phase)):
        while True:
            meta = k.read(folder/"meta.json")
            if len(meta["runs"]) > i:
                break
            require(follow and not meta.get("completed"), "missing completed run")
            time.sleep(2)
        run = meta["runs"][i]
        old,before,tick,binary = lab.origin(root,study,phase,arm)
        size = len(episodes)*6
        require(meta["study"] == journal.fingerprint(root/"study.json") and meta["role"] == phase
                and (run["arm"],run["part"],run["first"],run["count"]) == (arm,part,i*size,size)
                and (run["old"],run["before"],run["tick"],run["binary"]) == (old,before,tick,binary)
                and run["save"] == f"{phase}/states/{arm}-{part}.nvm", "unexpected replay origin")
        with (folder/"journal.jsonl").open() as stream:
            for _ in range(run["first"]):
                next(stream)
            seq = [json.loads(next(stream)) for _ in range(size)]
        key = identity(study,run,seq)
        receipt = dest/f"{i}.json"
        if receipt.exists():
            require(k.read(receipt)["identity"] == key, "changed run or verifier")
            continue
        peak = k.replay(root,phase,study,dict(runs=[dict(run,first=0)]),seq)
        verified = independent(root,phase,run,seq,exe)
        journal.store(receipt,dict(identity=key,peak=peak,verified=verified))
        print("checked",i,run["save"],flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    cli.add_argument("receipts",type=Path)
    cli.add_argument("--follow",action="store_true")
    args = cli.parse_args()
    collect(args.archive.resolve(),args.phase,args.receipts,args.follow)
