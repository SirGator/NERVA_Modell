"""H190. Permute blocks of real opposing demonstrations at fixed MM counters."""
import argparse
from itertools import product
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import confirmation_replay as exp, confirmation as rule, spacing_predict as forecast
from .terminal_audit import PORTS


def schedules():
    return ["".join(w) for w in product("NR",repeat=4) if w.count("N") % 2 == 0]


def observations(last, w, frames):
    """Recompute every optical transition, including the first after a splice."""
    x = exp.image(last)
    for grid in frames:
        active = exp.patterns(last,grid)
        z = (2*np.count_nonzero(w[:,active] > 0,axis=1) > len(active)).astype(np.int64)
        yield x,z
        last,x = grid,exp.image(grid)


def blocks(root, study):
    runs,rows = exp.records(root,"train",study)
    model,last,_ = exp.history(root/"start.nvm",exp.lab.START)
    grid = {}
    for symbol,run in zip("NR",(runs[0],runs[2]),strict=True):
        selected = []
        for episode,task in ((5,73),(4,72)):
            start = run["first"]+6*episode
            batch = rows[start:start+6]
            again = (task == 72) == (symbol == "N")
            for slot,r in enumerate(batch):
                require(r["arm"] == symbol*2 and r["task"] == task and r["slot"] == slot
                        and r["external"] == exp.lab.lab.teacher(["n"],again,slot)
                        and not r["sent"] and not r["executed"],"teaching source")
                selected.append(exp.sensor(root/"train",r).sum(2,dtype=np.int16))
        grid[symbol] = selected
    for i,(a,b) in enumerate(zip(grid["N"],grid["R"],strict=True)):
        require(np.array_equal(a,b) == (i not in (3,9)), "uncontrolled image change")
    # Within either course, the initial boundary changes only the first observation.
    shared = grid["N"][-1]
    result = {}
    for name,frames in grid.items():
        normal = list(observations(shared,model.w,frames))
        initial = list(observations(last,model.w,frames))
        require(all(np.array_equal(x,u) and np.array_equal(z,v)
                    for (x,z),(u,v) in zip(initial[1:],normal[1:],strict=True)), "splice")
        result[name] = normal
        if name == "N":
            origin = initial[0]
        else:
            require(all(np.array_equal(a,b) for a,b in zip(origin,initial[0],strict=True)), "initial MM state")
    return origin,result


def probe(d, trace, q):
    signs = np.sign(d.n*q-d.sx)
    ports = [PORTS.index(c) for c in "pz"]
    def read(weights):
        values = signs @ weights[ports].T
        require(np.array_equal(values[:,0],values[:,1]),"unequal cue responses")
        pattern = "".join("K" if v >= 0 else "-" for v in values[:,0])
        return dict(currents=values[:,0].tolist(),pattern=pattern,
                    hits=sum(a==b for a,b in zip(pattern,"K-K-K-K-",strict=True)))
    return dict(base=read(rule.weights(d)),trace=read(rule.weights(d,trace)),
                live=exp.count(trace.q),contacts=exp.count(trace.q[ports]))


def measure(root):
    study = exp.lab.verify(root)
    origin,images = blocks(root,study)
    q = np.stack([exp.feature(root/"tests",study["images"][str(t)],key)
                  for t,key in previews(root,study)])
    # Descriptive reference added after the initial end-state analysis.
    initial = probe(exp.memory(root/"start.nvm"),rule.Trace(),q)
    output = {}
    equal = None
    for course in schedules():
        d = exp.memory(root/"start.nvm")
        trace = rule.Trace()
        steps = []
        for index,name in enumerate(course):
            for i,(x,z) in enumerate(images[name]):
                if not index and not i:
                    x,z = origin
                rule.learn(d,x,z,{"trace":trace})
            steps.append(probe(d,trace,q))
        require(d.n == 288 and np.array_equal(rule.weights(d),rule.weights(d,trace,8)), "washout")
        if course.count("N")==2:
            if equal is None:
                equal = d
            require(exp.same(equal,d),"different final counters")
        output[course] = steps
        print(course,*(r["trace"]["pattern"] for r in steps),steps[-1]["base"]["pattern"],steps[-1]["live"])
    names = (Path(__file__),Path(rule.__file__),Path(exp.__file__),Path(__file__).with_name("H190.md"))
    return dict(protocol="H190",currents="eighths",inputs={p:journal.fingerprint(root/p)
                for p in ("train/audit.json","tests/audit.json","study.json")},
                source={p.name:journal.fingerprint(p) for p in names},initial=initial,steps=output)


def previews(root,study):
    # Already recorded before any test action. These frames never enter training.
    _,rows = exp.records(root,"tests",study)
    for t in forecast.TASKS:
        frame, = {(r["image"],r["sensor"]) for r in rows if r["slot"] == 0 and r["task"] == t}
        require(frame[0] == study["images"][str(t)], "changed preview")
        yield t,frame[1]


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.resolve().is_relative_to(args.archive.resolve()), "private output")
    out = measure(args.archive.resolve())
    args.output.parent.mkdir(exist_ok=True,parents=True)
    with args.output.open("x") as stream:
        stream.write(journal.compact(out))
    print(journal.fingerprint(args.output))
