"""H165. Advance local contacts and motor states together on the recorded passive input."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import dendrite, duration_study, lag_study, learning_lag, local_check
from . import order_build, order_probe, ordered_fields, tail_motor
from .long_audit import checked_lines
from .terminal_audit import read

MODES = learning_lag.MODES
same = tail_motor.m.same_state


def sample(mode, i, previous, present):
    require(mode in MODES and i>=0,"unknown history")
    if mode in ("original","current95") or (i==0 and mode=="repeat"):
        x = present
    else:
        x = previous
    return x, i>0 or mode not in ("lag95","current95")


def step(state, exe, row, currents, check):
    state,ticks,key = dendrite.motor_window(state,exe,row,currents)
    net = row["net"]
    changed = sum(a["motor"]!=b["motor"] for a,b in zip(ticks,net["bins"],strict=True))
    proposal = ([key] if key else [])!=net["keys"]
    if check:
        require(not proposal and currents==net["dendritic"]["current"]
                and all(same(t[k],u[k]) for t,u in zip(ticks,net["bins"],strict=True) for k in t),
                "reference trajectory")
    return state,key,dict(spike_ticks=changed,proposal=proposal)


def learn(seq,mode,x0,start,exe,frames,reader,target):
    d = dendrite.Dendrites()
    state,previous = start,x0
    trace = []
    for i,(r,present) in enumerate(zip(seq,frames,strict=True)):
        x,update = sample(mode,i,previous,present)
        z = np.asarray(r["net"]["dendritic"]["excitation"],dtype=np.int64)
        obs = d.advance(x,z,update)
        if mode=="original":
            require(obs==r["net"]["dendritic"],"reference counters")
        state,key,changes = step(state,exe,r,obs["current"],mode=="original")
        trace.append(dict(key=key,**changes))
        previous = present
    require(d.n==reader.d.n and all(np.array_equal(getattr(d,k),getattr(reader.d,k))
            for k in ("sx","sz","sxz")),"H162 learned contacts")
    require(state["tick"]==target["tick"] and (mode!="original" or same(state,target)),"clock or motor end")
    diff = {k:[i for i,(a,b) in enumerate(zip(state[k],target[k],strict=True)) if not same(a,b)]
            for k in ("motor","tail")}
    print(mode,d.n,sum(x["spike_ticks"] for x in trace),sum(x["proposal"] for x in trace),
          len(diff["motor"]),len(diff["tail"]),flush=True)
    return state,dict(n=d.n,trace=trace,changed=diff)


def training(root,groups,exe):
    meta,rows = order_probe.archive(root,"train")
    origin = read(root/"study.json")["parent"]
    start = tail_motor.header(root/"start.nvm",origin["sha256"])
    _,image,_ = local_check.history(root/"start.nvm",start["tick"])
    x0 = ordered_fields.encode(ordered_fields.counts(image))
    states,lessons = {},{}
    require(start["tick"]==order_build.START and len(rows)==288,"training coverage")
    for arm,run in zip(dendrite.ARMS,meta["runs"],strict=True):
        readers,last,target,sha = groups[arm]
        seq = rows[run["first"]:run["first"]+run["count"]]
        require(run["arm"]==arm and run["after"]==sha and len(seq)==96 and
                run["before"]==origin["sha256"] and run["previous"]==origin["last_action"]
                and all(r["arm"]==arm and r["role"]=="observe" and not r["sent"] and
                        r["executed"]==(run["previous"] if i==0 else []) for i,r in enumerate(seq)),
                "non-passive lesson")
        frames = [order_probe.view(root/"train",r)["ordered"] for r in seq]
        require(np.array_equal(frames[-1],last),"final input")
        print(arm,flush=True)
        lessons[arm] = {}
        for mode in MODES:
            states[arm,mode],lessons[arm][mode] = learn(seq,mode,x0,start,exe,frames,readers[mode],target)
    return states,lessons


def evaluate(root,groups,states,exe):
    study = {"H159":lag_study,"H161":duration_study}[root.name].verify(root)
    folder = root/"tests"
    archived = root.parent/"setup-H162"/(root.name+".json")
    ref = read(archived)
    meta,audit = (read(folder/f) for f in ("meta.json","audit.json"))
    require(ref["archive"]==meta["protocol"]==audit["protocol"]==root.name
            and ref["protocol"]=="H162" and ref["source"]==journal.fingerprint(Path(learning_lag.__file__))
            and ref["motor"]==tail_motor.receipt(exe.parent)
            and meta["completed"] and audit["replayed"] and meta["study"]==journal.fingerprint(root/"study.json")
            and audit["manifest_sha256"]==ref["tests"]==journal.fingerprint(folder/"meta.json")
            and ref["training"]==study["training"]==meta["lessons"],"reference provenance")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    trials = []
    for i,(run,t) in enumerate(zip(meta["runs"],ref["trials"],strict=True)):
        arm = t["arm"]
        readers,last,_,sha = groups[arm]
        pre = rows[run["first"]:run["first"]+run["count"]-3]
        require(i==t["trial"] and run["before"]==sha and all(
            r["trial"]==i and r["arm"]==arm and r["task"]==t["task"] and r["cue"]==[t["cue"]]
            and not r["executed"] for r in pre) and pre[-1]["role"]=="own" and
            all(r["role"]=="observe" and not r["sent"] for r in pre[:-1]),"common history")
        inputs = [last]+[order_probe.view(folder,r)["ordered"] for r in pre[:-1]]
        choices = {}
        for mode in MODES:
            state = states[arm,mode]
            keys = []
            for r,x in zip(pre,inputs,strict=True):
                state,key,_ = step(state,exe,r,readers[mode].current(x),mode=="original")
                keys.append(key)
            baseline = t["results"][mode]["keys"]
            require(len(keys)==len(baseline) and (mode!="original" or keys==baseline),"original decision")
            choices[mode] = dict(keys=keys,initial=baseline,free=keys[-1]!=baseline[-1],
                                 blocked=sum(a!=b for a,b in zip(keys[:-1],baseline[:-1],strict=True)))
        trials.append(dict(trial=i,arm=arm,choices=choices))
    summary = {}
    require(len(trials)==(60 if root.name=="H159" else 108) and
            sorted(i for p in ref["pairs"] for i in (p["a"],p["b"]))==list(range(len(trials))),"coverage")
    for arm in dendrite.ARMS:
        summary[arm] = {}
        for mode in MODES:
            cases = [t["choices"][mode] for t in trials if t["arm"]==arm]
            joint = reverse = 0
            for pair in ref["pairs"]:
                if pair["arm"]!=arm:
                    continue
                a,b = (trials[pair[k]]["choices"][mode]["keys"][-1] for k in ("a","b"))
                joint += a==pair["cue"] and b is None
                reverse += b==pair["cue"] and a is None
            out = dict(joint=joint,reverse=reverse,free=sum(t["free"] for t in cases),
                       blocked=sum(t["blocked"] for t in cases))
            print(root.name,arm,mode,out,flush=True)
            summary[arm][mode] = out
    return dict(reference=journal.fingerprint(archived),trials=trials,summary=summary)


def measure(directory):
    exe = tail_motor.verified(directory/"setup-H144")
    groups = learning_lag.training(directory/"H156")
    states,lessons = training(directory/"H156",groups,exe)
    tests = {name:evaluate(directory/name,groups,states,exe) for name in ("H159","H161")}
    return dict(protocol="H165",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H165.md")),
                training=journal.fingerprint(directory/"H156/train/meta.json"),lessons=lessons,tests=tests)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not any(args.output.resolve().is_relative_to(
            (args.directory/name).resolve()) for name in ("H156","H159","H161","setup-H162")),"new receipt")
    journal.store(args.output,measure(args.directory.resolve()))
