"""H162. Recompute local histories offline, retaining the actual onset of motor control."""
import argparse
from collections import defaultdict
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import dendrite, duration_study, lag_study, local_check, order_build, order_probe, order_replay
from . import ordered_fields, pattern_probe, tail_motor
from .long_audit import checked_lines
from .terminal_audit import read, PORTS

MODES = ("original","lag","repeat","current95","lag95")


def coefficient(d):
    return d.n*d.sxz-np.outer(d.sz,d.sx)


def histories(x0,x,z):
    require(len(x)==len(z)>1 and x.shape[1:]==x0.shape,"unequal history")
    prev = np.vstack((x0,x[:-1]))
    repeat = np.vstack((x[0],x[:-1]))
    histories = dict(original=(x,z),lag=(prev,z),repeat=(repeat,z),
                     current95=(x[1:],z[1:]),lag95=(prev[1:],z[1:]))
    readers = {mode:pattern_probe.Reader(*xy) for mode,xy in histories.items()}
    for a,b in (("original","lag"),("original","repeat"),("current95","lag95")):
        d,e = readers[a].d,readers[b].d
        current,activity = histories[a]
        previous,_ = histories[b]
        edge = previous[0]-current[-1]
        change = d.n*(activity.T@(previous-current))-np.outer(d.sz,edge)
        require(np.array_equal(e.sx-d.sx,edge) and np.array_equal(coefficient(e)-coefficient(d),change),
                "shift identity")
    d,e = readers["lag"].d,readers["repeat"].d
    require(np.array_equal(coefficient(d)-coefficient(e),np.outer(d.n*z[0]-d.sz,x0-x[0])),
            "first observation identity")
    return readers


def split(d,e,q,first,second):
    # Decompose the integer difference before applying the sign gate.
    require(d.n==e.n,"unequal lengths")
    delta = (coefficient(e)-coefficient(d))@(d.n*q-d.sx)
    center = coefficient(e)@(d.sx-e.sx)
    require(np.array_equal(np.array(second)-first,delta+center),"current identity")
    return delta,center


def training(root):
    study = order_build.verify(root)
    meta,rows = order_probe.archive(root,"train")
    _,last,_ = local_check.history(root/"start.nvm",study["parent"]["tick"])
    x0 = ordered_fields.encode(ordered_fields.counts(last))
    groups = {}
    for branch,run in zip(dendrite.ARMS,meta["runs"],strict=True):
        folder = root/"train"
        require(run["arm"]==branch and run["count"]==96 and run["before"]==study["parent"]["sha256"]
                and journal.fingerprint(root/run["save"])==run["after"],"wrong lesson origin")
        seq = rows[run["first"]:run["first"]+run["count"]]
        x = np.stack([order_probe.view(folder,r)["ordered"] for r in seq])
        z = np.array([r["net"]["dendritic"]["excitation"] for r in seq],dtype=np.int64)
        readers = histories(x0,x,z)
        ref = order_replay.memory(root/run["save"])
        require(ref.n==96 and all(np.array_equal(getattr(ref,k),getattr(readers["original"].d,k))
                                  for k in ("sx","sz","sxz")),"learned history")
        groups[branch] = (readers,x[-1],tail_motor.header(root/run["save"],run["after"]),run["after"])
    return groups


def simulate(pre,inputs,readers,start,exe):
    signals = {mode:[r.current(x) for x in inputs] for mode,r in readers.items()}
    results = {}
    p = PORTS.index(pre[0]["cue"][0])
    onset = pre[0].get("preview",1)
    for mode in MODES:
        current = signals[mode]
        state,keys = start,[]
        for row,v in zip(pre,current,strict=True):
            state,ticks,key = dendrite.motor_window(state,exe,row,v)
            keys.append(key)
            if mode=="original":
                require(v==row["net"]["dendritic"]["current"] and
                        row["net"]["keys"]==([key] if key else []) and
                        all(tail_motor.m.same_state(t[k],u[k])
                            for t,u in zip(ticks,row["net"]["bins"],strict=True) for k in t),
                        "original trajectory")
        results[mode] = dict(keys=keys,current=[v[p] for v in current],at_onset=current[onset][p])
    for a,b in (("original","lag"),("original","repeat"),("current95","lag95")):
        delta,center = split(readers[a].d,readers[b].d,inputs[onset],
                             signals[a][onset],signals[b][onset])
        results[b].update(versus=a,coefficient=int(delta[p]),center=int(center[p]))
    return results


def contrast(a,b,mode):
    x,y = (t["results"][mode] for t in (a,b))
    u,v = x["at_onset"],y["at_onset"]
    key,other = x["keys"][-1],y["keys"][-1]
    require(a["task"]%2==0 and b["task"]==a["task"]+1 and a["cue"]==b["cue"],"opposing pair")
    return dict(copy=u,wait=v,difference=u-v,separated=(u<0)!=(v<0),signed=u>=0>v,
                joint=key==a["cue"] and other is None,reverse=other==b["cue"] and key is None,
                equal=key==other)


def measure(root):
    study = {"H159":lag_study,"H161":duration_study}[root.name].verify(root)
    folder = root/"tests"
    meta,report = (read(folder/f) for f in ("meta.json","audit.json"))
    require(meta["completed"] and meta["protocol"]==root.name==report["protocol"] and report["replayed"]
            and report["manifest_sha256"]==journal.fingerprint(folder/"meta.json")
            and meta["study"]==journal.fingerprint(root/"study.json") and meta["lessons"]==study["training"],
            "unverified tests")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    groups = training(root.parent/"H156")
    exe = tail_motor.verified(root.parent/"setup-H144")
    trials = []
    paired = defaultdict(list)
    for i,run in enumerate(meta["runs"]):
        arm = run["arm"]
        readers,last,start,sha = groups[arm]
        seq = rows[run["first"]:run["first"]+run["count"]]
        gate = len(seq)-4
        pre = seq[:gate+1]
        r = seq[0]
        require(run["before"]==sha and all(t["trial"]==i and t["arm"]==arm and not t["executed"]
                for t in pre) and all(t["role"]=="observe" and not t["sent"] for t in pre[:-1])
                and pre[-1]["role"]=="own","unmatched history")
        preview,visible = r.get("preview",1),r.get("visible",1)
        require(preview+visible==gate and pre[preview-1]["external"]==r["cue"],"cue onset")
        inputs = [last]+[order_probe.view(folder,t)["ordered"] for t in pre[:-1]]
        result = simulate(pre,inputs,readers,start,exe)
        t = dict(trial=i,arm=arm,preview=preview,visible=visible,cue=r["cue"][0],
                 task=r["task"],results=result)
        trials.append(t)
        paired[arm,preview,visible,r["task"]//2,t["cue"]].append(t)
    pairs = []
    for (arm,preview,visible,kind,cue),batch in paired.items():
        a,b = sorted(batch,key=lambda t:t["task"])
        pairs.append(dict(arm=arm,preview=preview,visible=visible,first=2*kind,cue=cue,
                          a=a["trial"],b=b["trial"],modes={m:contrast(a,b,m) for m in MODES}))
    require(2*len(pairs)==len(trials)==(60 if root.name=="H159" else 108),"coverage")
    for arm in dendrite.ARMS:
        for mode in MODES:
            subset = [p["modes"][mode] for p in pairs if p["arm"]==arm]
            print(arm,mode,len(subset),[sum(p[k] for p in subset) for k in
                ("joint","reverse","signed","separated")],sum(p["difference"]>0 for p in subset),flush=True)
    return dict(protocol="H162",archive=root.name,training=study["training"],tests=report["manifest_sha256"],
                source=journal.fingerprint(Path(__file__)),plan=journal.fingerprint(Path(__file__).with_name("H162.md")),
                motor=tail_motor.receipt(exe.parent),trials=trials,pairs=pairs)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive")
    journal.store(args.output,measure(args.archive.resolve()))
