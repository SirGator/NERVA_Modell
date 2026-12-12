"""H175. Repeat the first three sensor windows from the same unmodified H174 state."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import numpy as np
from observatory import journal
from . import context_shift as shift, correction_study as lab, duration_replay, hundred, terminal_audit as k
from .audit import require
from .letter_optics import sensor
from .long_audit import checked_lines


def frame(raw,offset):
    require(raw.shape == (800,shift.WIDTH,3) and raw.dtype == np.uint8 and 0 <= offset < shift.WIDTH,
            "sensor geometry")
    moved = raw.copy()
    moved[:shift.HEIGHT] = np.roll(raw[:shift.HEIGHT],offset,axis=1)
    return b"P6\n1280 800\n255\n"+moved.tobytes()


def controls(row):
    offsets = {1:["one"],shift.WIDTH//2:["half"]}
    if row["first"] is not None:
        offsets.setdefault(row["first"],[]).append("selected")
    return offsets


def trial(root,study,case,run,batch,row,work,peak):
    old,before,tick,binary = lab.origin(root,study,"tests",case.arm)
    require((run["old"],run["before"],run["tick"],run["binary"]) == (old,before,tick,binary)
            and journal.fingerprint(root/old) == before
            and journal.fingerprint(root/binary) == study["artifacts"][binary]
            and hundred.sizes(root/binary) == study["dims"], "replay origin")
    prefix = batch[:3]
    inputs = [sensor(root/"tests",r) for r in prefix]
    require(case.gate == 2 and not any(r["executed"] for r in prefix) and
            sha256(inputs[0].tobytes()).hexdigest() == row["preview"]
            and prefix[1]["net"]["dendritic"]["current"] == row["original"], "initial sensors")
    cue = k.PORTS.index(case.cue)
    results = []
    for offset,labels in controls(row).items():
        guard = hundred.budget(work,k.N,study["dims"],peak)
        path = work/"shifted.ppm"
        nets = []
        with hundred.process(root/binary,k.N,root/old,expected_tick=tick) as (info,query):
            for raw in inputs:
                path.write_bytes(frame(raw,offset))
                nets.append(query(path,[]))
        require(info["peak"] < guard["reserve"], "memory guard")
        peak = max(peak,info["peak"])
        current = nets[1]["dendritic"]["current"][cue]
        require(current == row["d96"][offset]+row["rest"][offset], "shifted local current")
        flip = (current >= 0) != (row["current"] >= 0)
        require("selected" not in labels or flip, "selection")
        source,actual = prefix[2]["sent"],nets[2]["keys"]
        arrivals = sum(x["motor_arrivals"] != y["motor_arrivals"]
                       for r,n in zip(prefix,nets,strict=True)
                       for x,y in zip(r["net"]["bins"],n["bins"],strict=True))
        results.append(dict(trial=batch[0]["trial"],arm=case.arm,cue=case.cue,task=case.task,
                            offset=offset,labels=labels,original=source,issued=actual,change=source != actual,
                            flip=flip,current=current,original_current=row["current"],
                            agrees=actual == ([case.cue] if current >= 0 else []),
                            changed_arrivals=arrivals,fired=[n["local"]["fired"] for n in nets],
                            key_proposals=[n["keys"] for n in nets],peak=info["peak"]))
    return results,peak


def counts(rows):
    return dict(cases=len(rows),changes=sum(r["change"] for r in rows),flips=sum(r["flip"] for r in rows),
                changes_without_flip=sum(r["change"] and not r["flip"] for r in rows),
                flips_without_change=sum(r["flip"] and not r["change"] for r in rows),
                agrees=sum(r["agrees"] for r in rows),arrivals=sum(r["changed_arrivals"] > 0 for r in rows),
                different_key=sum(r["issued"] not in ([],[r["cue"]]) for r in rows))


def completed(folder,i,follow):
    while True:
        meta = k.read(folder/"meta.json")
        if len(meta["runs"]) > i:
            run = meta["runs"][i]
            with (folder/"journal.jsonl").open() as stream:
                for _ in range(6*i):
                    next(stream)
                rows = [json.loads(next(stream)) for _ in range(6)]
            return run,rows
        require(follow and not meta.get("completed"), "missing test")
        time.sleep(3)


def digest(run,batch):
    return sha256(journal.compact([run,batch]).encode()).hexdigest()


def measure(root,inputs,work,follow):
    study = lab.verify(root)
    folder = root/"tests"
    data = k.read(inputs)
    require(data["protocol"] == "H175" and data["source"] == journal.fingerprint(Path(shift.__file__))
            and data["height"] == 26 and data["width"] == 1280 and data["study"] == journal.fingerprint(root/"study.json")
            and data["training"] == journal.fingerprint(root/"train/audit.json"), "sweep or source")
    by_key = {(r["arm"],r["cue"],r["task"]):r for r in data["rows"]}
    observed,results,peak = [],[],0
    for i,case in enumerate(lab.schedule()):
        run,batch = completed(folder,i,follow)
        duration_replay.validate(case,i,6*i,run,batch)
        observed.append(digest(run,batch))
        row = by_key.pop((case.arm,case.cue,case.task))
        part,peak = trial(root,study,case,run,batch,row,work,peak)
        results.extend(part)
        print(i,case.arm,case.task,case.cue,counts(part),flush=True)
    require(not by_key, "unused cases")
    while not (folder/"audit.json").exists():
        require(follow,"missing test audit")
        time.sleep(3)
    shift.validate(root,inputs)
    meta = k.read(folder/"meta.json")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(observed == [digest(run,rows[6*i:6*i+6]) for i,run in enumerate(meta["runs"])],
            "recording changed")
    groups = {}
    for label in ("one","half","selected"):
        group = [r for r in results if label in r["labels"]]
        groups[label] = counts(group)
        print(label,groups[label],flush=True)
    return dict(protocol="H175",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H175.md")),
                archive=journal.fingerprint(folder/"audit.json"),sweep=journal.fingerprint(inputs),
                peak=peak,groups=groups,results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("sweep",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--follow",action="store_true")
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve measurements")
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        result = measure(args.archive.resolve(),args.sweep.resolve(),Path(tmp),args.follow)
    with args.output.open("x") as stream:
        stream.write(journal.compact(result))
