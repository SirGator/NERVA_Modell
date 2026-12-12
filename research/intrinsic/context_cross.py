"""H160. Cross archived local current histories with fixed, measured motor inputs."""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import dendrite, lag_study, local_check, order_probe, order_replay, ordered_fields, tail_motor
from .letter_optics import sensor
from .long_audit import checked_lines
from .terminal_audit import read

ARMS = dendrite.ARMS
MODES = ("all","first","second","third")


def outcome(a,b,result):
    if a==b:
        return "same" if result==a else "split"
    return "follow" if result==b else ("stay" if result==a else "third")


def substitute(a,b,mode):
    require(len(a)==len(b)==3 and mode in MODES,"three-window intervention")
    return [y if mode in ("all",MODES[i+1]) else x
            for i,(x,y) in enumerate(zip(a,b,strict=True))]


def align(a,b):
    require(len(a)==len(b)==3,"prefix length")
    for j,(x,y) in enumerate(zip(a,b,strict=True)):
        require(x["slot"]==y["slot"]==j and all(x[k]==y[k] for k in
                ("episode","task","cue","external","role","image","sensor")),"different screen or task")
        require(not x["executed"] and not y["executed"] and
                (j==2 or not x["sent"] and not y["sent"]),"unexpected feedback")


def archive(root):
    study = lag_study.verify(root)
    folder = root/"tests"
    meta,report = (read(folder/f) for f in ("meta.json","audit.json"))
    require(meta["protocol"]==report["protocol"]=="H159" and meta.get("completed")
            and report["replayed"] and report["manifest_sha256"]==journal.fingerprint(folder/"meta.json")
            and meta["study"]==journal.fingerprint(root/"study.json") and meta["lessons"]==study["training"],
            "source archive")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==360 and len(meta["runs"])==60,"test count")
    prior = root.parent/"H156"
    train,lessons = order_probe.archive(prior,"train")
    starts,streams = {},{}
    last_sensor = None
    for name,r in zip(ARMS,train["runs"],strict=True):
        checkpoint = root/r["save"]
        require(r["arm"]==name and r["count"]==96 and study["artifacts"][r["save"]]==r["after"],
                "training state")
        starts[name] = tail_motor.header(checkpoint,r["after"])
        _,last,_ = local_check.history(checkpoint,starts[name]["tick"])
        lesson = lessons[r["first"]+95]
        require(lesson["arm"]==name and (last_sensor is None or last_sensor==lesson["sensor"])
                and np.array_equal(last,sensor(prior/"train",lesson).sum(2)), "different prior image")
        last_sensor = lesson["sensor"]
        x0 = ordered_fields.encode(ordered_fields.counts(last))
        d = order_replay.memory(checkpoint)
        require(d.n==96,"training duration")
        w = d.n*d.sxz-np.outer(d.sz,d.sx)
        for part in range(20):
            index = 20*ARMS.index(name)+part
            run = meta["runs"][index]
            require(run["first"]==6*index and run["count"]==6 and run["arm"]==name
                    and run["before"]==r["after"] and run["old"]==r["save"],"motor origin")
            seq = rows[6*index:6*index+3]
            align(rows[6*part:6*part+3],seq)
            require(all((s["arm"],s["trial"],s["episode"])==(name,index,part) for s in seq),
                    "archive order")
            inputs = [x0]+[order_probe.view(folder,s)["ordered"] for s in seq[:2]]
            values = [(w@(d.n*x-d.sx)).tolist() for x in inputs]
            require(values==[s["net"]["dendritic"]["current"] for s in seq],"incorrect delayed currents")
            streams[name,part] = (seq,values)
    return report["manifest_sha256"],study["training"],last_sensor,starts,streams


def replay(start,exe,seq,values,original=False):
    state = start
    keys = []
    for r,v in zip(seq,values,strict=True):
        state,ticks,key = dendrite.motor_window(state,exe,r,v)
        if original:
            require(r["net"]["keys"]==([key] if key else []) and
                    all(tail_motor.m.same_state(t[k],u[k])
                        for t,u in zip(ticks,r["net"]["bins"],strict=True) for k in t),
                    "original motor mismatch")
        keys.append(key)
    require(seq[2]["sent"]==([keys[2]] if keys[2] else []) or not original,"original first key")
    return keys


def measure(root):
    digest,training,last,starts,streams = archive(root)
    exe = tail_motor.verified(root.parent/"setup-H144")
    results = []
    for row in ARMS:
        for column in (*ARMS,"zero","fast"):
            real = column in ARMS
            diagonal = column==row
            modes = MODES if real and not diagonal else ("all",)
            trials = []
            for part in range(20):
                seq,base = streams[row,part]
                a = next(iter(seq[2]["sent"]),None)
                if real:
                    alt,values = streams[column,part]
                    b = next(iter(alt[2]["sent"]),None)
                    arrivals = sum(t["motor_arrivals"]!=u["motor_arrivals"]
                                   for x,y in zip(seq,alt,strict=True)
                                   for t,u in zip(x["net"]["bins"],y["net"]["bins"],strict=True))
                    events = sum(x["net"]["local"]["fired"]!=y["net"]["local"]["fired"]
                                 for x,y in zip(seq,alt,strict=True))
                else:
                    values = [[0 if column=="zero" else -1]*dendrite.K for _ in seq]
                    b = arrivals = events = None
                keys,counts = {},{}
                for mode in modes:
                    currents = substitute(base,values,mode)
                    keys[mode] = replay(starts[row],exe,seq,currents,diagonal)
                    if real:
                        counts[mode] = outcome(a,b,keys[mode][2])
                trials.append(dict(trial=seq[0]["trial"],task=seq[0]["task"],cue=seq[0]["cue"][0],
                                   keys=keys["all"],choices=keys,outcomes=counts,arrivals=arrivals,
                                   local=events,row_key=a,column_key=b))
            summary = {k:dict(Counter(t["outcomes"][k] for t in trials)) for k in modes} if real else {}
            different = starts[row]!=starts[column] if real else None
            scores = order_probe.score(trials)
            result = dict(row=row,column=column,different_start=different,scores=scores,
                          counts=summary,trials=trials)
            print(row,column,different,scores,summary,flush=True)
            results.append(result)
    return dict(protocol="H160",training=training,tests=digest,prior=last,
                source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H160.md")),
                motor=tail_motor.receipt(exe.parent),results=results)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive")
    journal.store(args.output,measure(args.archive.resolve()))
