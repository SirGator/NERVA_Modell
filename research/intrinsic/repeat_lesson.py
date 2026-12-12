"""H169. Continue six actual checkpoints for one more recorded H156 course."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from .audit import require
from . import clause_study, dendrite, hundred, lag_study, local_check, order_build
from . import order_probe, order_replay, ordered_fields, passive_motor, passive_network, tail_motor
from .learning_lag import coefficient
from .local_pattern import patterns
from .terminal_audit import N, read

AFTER = clause_study.lab.AFTER
ARMS = clause_study.ARMS
MODES = ("frozen","learn")


def same(d,e):
    return d.n==e.n and all(np.array_equal(getattr(d,k),getattr(e,k)) for k in ("sx","sz","sxz"))


def boundary(d,e,x,z,y,t):
    """Second course replaces its first observation (x,z) with (y,t)."""
    u,v,w = y-x,t-z,np.outer(t,y)-np.outer(z,x)
    require(e.n==2*d.n and np.array_equal(e.sx,2*d.sx+u) and np.array_equal(e.sz,2*d.sz+v)
            and np.array_equal(e.sxz,2*d.sxz+w),"unexpected observation beyond the boundary")
    change = 2*d.n*w-2*np.outer(v,d.sx)-2*np.outer(d.sz,u)-np.outer(v,u)
    require(np.array_equal(coefficient(e),4*coefficient(d)+change),"coefficient correction")
    return dict(inputs=int(np.count_nonzero(u)),excitations=int(np.count_nonzero(v)),
                products=int(np.count_nonzero(w)),coefficients=int(np.count_nonzero(change)))


def image(last):
    return ordered_fields.encode(ordered_fields.counts(last))


def step(d,x,z,learn,net,state,exe):
    expected = d.advance(x,z,learn)
    require(expected==net["dendritic"],"independent contact calculation")
    state,_,_ = passive_motor.step(state,exe,dict(net=net,executed=[]),expected["current"],True)
    return state


def rollout(binary,start,save,mode,lag,seq,folder,tmp,exe,peak):
    d = order_replay.memory(start)
    model,last,_ = local_check.history(start,AFTER)
    state = tail_motor.header(start,journal.fingerprint(start))
    require(d.n==len(seq)==96 and state["tick"]==AFTER,"resume after exactly 16 lessons")
    guard = hundred.budget(tmp,N,hundred.sizes(binary),peak)
    path = tmp/"sensor.ppm"
    previous = image(last)
    records,upstream = [],[]
    with hundred.process(binary,N,start,save,expected_tick=AFTER) as (info,query):
        for i,r in enumerate(seq):
            journal.restore_frame(folder,r["sensor"],path)
            net = query(path,[])
            grid = dendrite.sensor(folder,r).sum(2,dtype=np.int16)
            active = patterns(last,grid)
            z = (model.w[:,active]>0).sum(axis=1)
            current = order_probe.view(folder,r)["ordered"]
            x = previous if lag else current
            if i==0:
                first = x,z
            else:
                require(z.tolist()==r["net"]["dendritic"]["excitation"],"different later observation")
            state = step(d,x,z,mode=="learn",net,state,exe)
            upstream.append(passive_network.upstream(net))
            records.append(dict(index=r["i"],sensor=r["sensor"],net=net))
            last,previous = grid,current
    final = order_replay.memory(save)
    require(0<info["peak"]<guard["reserve"] and same(d,final) and
            tail_motor.m.same_state(state,tail_motor.header(save,journal.fingerprint(save))),"course endpoint")
    trace = save.with_suffix(".json.gz")
    journal.store(trace,records)
    receipt = dict(endpoint=journal.fingerprint(save),trace=journal.fingerprint(trace),peak=info["peak"],
                   observations=d.n,contacts=int(np.count_nonzero(coefficient(d))),
                   proposals=sum(bool(v["net"]["keys"]) for v in records))
    return receipt,first,d,upstream


def sources(directory):
    lesson = directory/"H156"
    original = order_build.verify(lesson)
    study = lag_study.verify(directory/"H159")
    core = directory/"setup-H165/core"
    receipt = read(core/"summary.json")
    require(receipt["protocol"]=="H165" and receipt["training"]==study["training"]
            and receipt["source"]==journal.fingerprint(Path(passive_network.__file__))
            and receipt["reference"]==journal.fingerprint(core.parent/"summary.json")
            and receipt["learned"]==journal.fingerprint(core/"balanced")
            and receipt["held"]==study["artifacts"]["hold"],"H165 identity")
    starts = {}
    for arm in ARMS:
        timing,group = arm.split("-")
        base = f"train/states/{group}-0.nvm"
        path,expected = ((lesson/base,study["artifacts"][base]) if timing=="current" else
                         (core/(group+".nvm"),receipt["endpoints"][group]))
        require(journal.fingerprint(path)==expected,"starting checkpoint")
        starts[arm] = path
    programs = {"current":dict(frozen=lesson/"hold",learn=lesson/"balanced"),
                "lag":dict(frozen=directory/"H159/hold",learn=core/"balanced")}
    for group in programs.values():
        for binary in group.values():
            require(hundred.sizes(binary)==original["dims"],"network size")
    return starts,programs,dict(protocol="H169",training=study["training"],
            source=journal.fingerprint(Path(__file__)),plan=journal.fingerprint(Path(__file__).with_name("H169.md")),
            starts={k:journal.fingerprint(p) for k,p in starts.items()},
            programs={k:{m:journal.fingerprint(p) for m,p in g.items()} for k,g in programs.items()})


def measure(directory,out):
    starts,programs,spec = sources(directory)
    lesson = directory/"H156"
    meta,rows = order_probe.archive(lesson,"train")
    exe = tail_motor.verified(directory/"setup-H144")
    _,last,_ = local_check.history(lesson/"start.nvm",order_build.START)
    x0 = image(last)
    results,peak = {},0
    out.mkdir()
    with TemporaryDirectory(dir=out) as work:
        for arm,start in starts.items():
            timing,group = arm.split("-")
            lag = timing=="lag"
            run = meta["runs"][dendrite.ARMS.index(group)]
            seq = rows[run["first"]:run["first"]+run["count"]]
            require(run["arm"]==group and all(r["arm"]==group and not r["sent"] and
                    r["executed"]==(["k"] if i==0 else []) for i,r in enumerate(seq)),"passive history")
            original = order_replay.memory(start)
            x = x0 if lag else order_probe.view(lesson/"train",seq[0])["ordered"]
            z = np.array(seq[0]["net"]["dendritic"]["excitation"],dtype=np.int64)
            paths = [out/f"{arm}-{mode}.nvm" for mode in MODES]
            result = {}
            for mode,path in zip(MODES,paths,strict=True):
                record,first,d,upstream = rollout(programs[timing][mode],start,path,mode,lag,
                                                  seq,lesson/"train",Path(work),exe,peak)
                if mode=="frozen":
                    require(same(original,d),"fixed contacts changed")
                    ref = upstream
                else:
                    require(upstream==ref and passive_network.unchanged(paths[0])==passive_network.unchanged(path),
                            "different upstream arrivals or core")
                    result["boundary"] = boundary(original,d,x,z,*first)
                peak = max(peak,record["peak"])
                result[mode] = record
                print(arm,mode,record["observations"],record["contacts"],record["proposals"],peak,flush=True)
            results[arm] = result
            print("edge",result["boundary"],flush=True)
    require(sources(directory)[2]==spec,"source change")
    return dict(spec,results=results,peak=peak,motor=tail_motor.receipt(exe.parent))


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and args.output.resolve().parent==args.directory.resolve(),"new sibling archive")
    journal.store(args.output/"course.json",measure(args.directory.resolve(),args.output.resolve()))
