"""H192. Continue the entire muted H135 checkpoint on the same MM lessons as H186 NN."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from . import dendrite, hundred, long_build, majority_course as old, order_replay
from . import panel_memory, passive_motor, repeat_lesson, spacing_study as prior
from . import tail_motor, terminal_audit as k
from .audit import require
from .hundred_controls import change
from .letter_optics import sensor
from .local_check import history
from .local_pattern import patterns
from .long_audit import checked_lines

START, END = old.order_build.START, old.END
PARENT = "train/states/muted-1.nvm"
ORIGINAL = "train/states/NN-0.nvm"


def generate(directory):
    files = old.generate(directory)
    source = k.read(directory/"H183/training.json")
    require(source["files"] == long_build.hashes(files),"MM sources")
    # Only the incoming legacy checkpoint identifier changes. The model and
    # outgoing checkpoint format stay identical, including the motor coupling.
    f = "hundred/checkpoint.rs"
    files[f] = change(files[f],'b"NV135C01"','b"NV135M01"')
    return files


def lesson_rows(directory):
    for i,batch in enumerate(old.inputs(directory)):
        if i < 3:
            yield batch
    folder = directory/"H186/train"
    meta = k.read(folder/"meta.json")
    audit = k.read(folder/"audit.json")
    run = meta["runs"][0]
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
            and meta["study"] == journal.fingerprint(folder.parent/"study.json")
            and run["save"] == ORIGINAL and run["first"] == 0 and run["count"] == 48
            and journal.fingerprint(folder.parent/ORIGINAL) == run["after"], "NN lessons")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"],lambda i:i < 48)
    require(len(rows) == 48 and all(r["arm"] == "NN" and r["role"] == "observe" and
            not r["sent"] and not r["executed"] for r in rows), "passive lessons only")
    yield folder,run,rows


def start(directory):
    folder = directory/"H135"
    audit = k.read(folder/"train/audit.json")
    origin = audit["endpoints"][PARENT]
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(folder/"train/meta.json")
            and origin["sha256"] == journal.fingerprint(folder/PARENT) and origin["tick"] == START
            and origin["last_action"] == ["e"], "H135 origin")
    with (folder/PARENT).open("rb") as f:
        require(f.read(8) == b"NV135M01", "muted checkpoint")
    return origin


def train(root,tmp):
    directory = root.parent
    origin = start(directory)
    model,last,spikes = history(directory/"H135"/PARENT,START)
    d = dendrite.Dendrites()
    exe = tail_motor.verified(directory/"setup-H144")
    motor = tail_motor.header(directory/"H135"/PARENT,origin["sha256"])
    binary = root/"majority"
    x = repeat_lesson.image(last)
    parts,trace = [],[]
    ppm = tmp/"sensor.ppm"
    area = np.zeros_like(model.w,dtype=bool)
    peak = 0
    before = directory/"H135"/PARENT
    for folder,run,rows in lesson_rows(directory):
        tick = START+32*d.n
        require(run["tick"] == tick == motor["tick"], "clock")
        guard = hundred.budget(root,k.N,hundred.sizes(binary),peak)
        save = root/("M.nvm" if folder.parent.name == "H186" else f"step-{d.n+len(rows)}.nvm")
        used = np.zeros_like(area)
        effective = np.zeros_like(d.sxz,dtype=bool)
        with hundred.process(binary,k.N,before,save,expected_tick=tick) as (info,query):
            for r in rows:
                # The pending own copy belongs to this branch, never to the film's observer.
                prev = origin["last_action"] if not d.n else []
                journal.restore_frame(folder,r["sensor"],ppm)
                net = query(ppm,prev)
                grid = sensor(folder,r).sum(2,dtype=np.int16)
                active = patterns(last,grid)
                drive = model.advance(active,None,False)
                for key in prev:
                    drive[k.PORTS.index(key)] -= 128
                fired = [j for j,v in enumerate(drive) if v >= 8]
                require(net["local"] == dict(active=active,drive=drive,fired=fired,coupled=True,
                        contacts=int(np.count_nonzero(model.w)),up=0,down=0,formed=0,removed=0),
                        "changed associations")
                for j in fired:
                    spikes[j] += 1
                used[:,active] |= model.w[:,active] > 0
                effective |= (old.coefficient(d) != 0) & (d.n*x != d.sx)
                obs = panel_memory.advance(d,x,old.local_z(model,active,"MM"),True)
                require(obs == net["dendritic"],"independent MM counters")
                motor,_,_ = passive_motor.step(motor,exe,dict(net=net,executed=prev),obs["current"],True)
                trace.append(dict(index=r["i"],sensor=r["sensor"],executed=prev,net=net))
                x,last = repeat_lesson.image(grid),grid
        digest = journal.fingerprint(save)
        frozen,grid,counts = history(save,tick+32*len(rows))
        require(np.array_equal(grid,last) and np.array_equal(frozen.w,model.w) and counts == spikes
                and repeat_lesson.same(d,order_replay.memory(save))
                and tail_motor.m.same_state(motor,tail_motor.header(save,digest))
                and 0 < info["peak"] < guard["reserve"], "learned endpoint")
        peak = max(peak,info["peak"])
        area |= used
        parts.append(dict(archive=folder.parent.name,arm=run["arm"],manifest=journal.fingerprint(folder/"meta.json"),
                          n=d.n,used=int(used.sum()),contributing=int(effective.sum()),after=digest,
                          save=save.name,peak=info["peak"],guard=guard))
        print(parts[-1],flush=True)
        before = save
    require(d.n == 288 and motor["tick"] == END,"coverage")
    log = root/"M.json.gz"
    journal.store(log,trace)
    return dict(origin=origin,parts=parts,trace=journal.fingerprint(log),peak=peak,
                contacts=int(np.count_nonzero(model.w)),used=int(area.sum()))


def build(root):
    directory = root.parent
    reference = directory/"H186"
    study = prior.verify(reference)
    require(not any((root/p).exists() for p in ("training.json","C.nvm","M.nvm","majority","signed")),
            "new training directory")
    files = generate(directory)
    with TemporaryDirectory(dir=directory) as work:
        tmp = Path(work)
        long_build.compile_models(tmp,files)
        shutil.copy2(tmp/"balanced",root/"majority")
        shutil.copy2(reference/"signed",root/"signed")
        shutil.copy2(reference/ORIGINAL,root/"C.nvm")
        require(all(hundred.sizes(root/f) == study["dims"] for f in ("majority","signed")), "model size")
        result = train(root,tmp)
    record = dict(protocol="H192",results=result,reference=journal.fingerprint(reference/"study.json"),
                  files=long_build.hashes(files),end=END,source=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H192.md")),
                  artifacts={f:journal.fingerprint(root/f) for f in ("C.nvm","M.nvm","majority","signed")})
    journal.store(root/"training.json",record)
    print(record["artifacts"])


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
