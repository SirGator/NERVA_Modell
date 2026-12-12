"""H169. Test the two continuations on H166 images only up to the first free output."""
import argparse
from collections import Counter
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from .audit import require
from . import clause_replay, clause_study, dendrite, hundred, local_check, order_probe, order_replay
from . import passive_network, repeat_lesson as course, tail_motor
from .learning_lag import coefficient
from .local_pattern import patterns
from .long_audit import checked_lines
from .terminal_audit import N, PORTS, read

TICK = course.AFTER+96*32


def difference(d,e,q,base,new):
    require(d.n==96 and e.n==192,"course lengths")
    c,b = coefficient(d),coefficient(e)
    weights = (b-4*c)@(2*(d.n*q-d.sx))
    center = b@(2*d.sx-e.sx)
    require(np.array_equal(new-8*base,weights+center),"boundary current")
    return weights,center


def starts(directory,study):
    initial,_,spec = course.sources(directory.parent)
    saved = read(directory/"course.json")
    require(all(v==saved[k] for k,v in spec.items()) and saved["training"]==study["training"]
            and saved["programs"]["lag"]["frozen"]==study["artifacts"]["hold"],"course archive")
    origins = {}
    for arm,start in initial.items():
        require(study["artifacts"][f"train/states/{arm}-0.nvm"]==saved["starts"][arm],"starting state")
        paths = []
        for mode in course.MODES:
            path = directory/f"{arm}-{mode}.nvm"
            paths.append(path)
            record = saved["results"][arm][mode]
            require(record["endpoint"]==journal.fingerprint(path) and
                    record["trace"]==journal.fingerprint(path.with_suffix(".json.gz")),"endpoint changed")
            model,last,_ = local_check.history(path,TICK)
            origins[arm,mode] = (path,order_replay.memory(path),tail_motor.header(path,record["endpoint"]),
                                 model,last,course.image(last))
        require(course.same(order_replay.memory(start),origins[arm,"frozen"][1])
                and passive_network.unchanged(paths[0])==passive_network.unchanged(paths[1]),"control mismatch")
    return origins


def trial(origin,seq,exe,root,tmp,peak):
    start,d,state,model,last,x = origin
    binary = root/"hold"
    guard = hundred.budget(tmp,N,hundred.sizes(binary),peak)
    path = tmp/"sensor.ppm"
    records = []
    with hundred.process(binary,N,start,None,expected_tick=TICK) as (info,query):
        for r in seq:
            require(not r["executed"],"feedback before first choice")
            journal.restore_frame(root/"tests",r["sensor"],path)
            net = query(path,[])
            current = dendrite.sensor(root/"tests",r).sum(2,dtype=np.int16)
            z = (model.w[:,patterns(last,current)]>0).sum(axis=1)
            state = course.step(d,x,z,False,net,state,exe)
            last,x = current,order_probe.view(root/"tests",r)["ordered"]
            records.append(net)
    require(0<info["peak"]<guard["reserve"],"peak memory")
    return records,info["peak"]


def compare(pair,seq,case,origins,folder):
    a,b = pair
    require(all(passive_network.upstream(s)==passive_network.upstream(t)
                for s,t in zip(a,b,strict=True)),"upstream changes")
    original = [r["net"] for r in seq]
    currents = [np.asarray(t[1]["dendritic"]["current"],dtype=np.int64) for t in (original,a,b)]
    require(np.array_equal(currents[0],currents[1]),"frozen rates")
    d,e = (origins[case.arm,mode][1] for mode in course.MODES)
    q = order_probe.view(folder,seq[0])["ordered"]
    weights,center = difference(d,e,q,currents[1],currents[2])
    p = PORTS.index(case.cue)
    keys = [next(iter(t[2]["keys"]),None) for t in (original,a,b)]
    return dict(trial=seq[0]["trial"],arm=case.arm,task=case.task,cue=case.cue,keys=keys,
                values=[int(t[p]) for t in currents],weights=int(weights[p]),center=int(center[p]),
                signs=int(np.count_nonzero((currents[1]<0)!=(currents[2]<0))),
                changed=bool((currents[1][p]<0)!=(currents[2][p]<0)))


def summarize(trials):
    summary = {}
    for arm in course.ARMS:
        sample = [t for t in trials if t["arm"]==arm]
        require(len(sample)==16,"arm coverage")
        groups = {}
        for cue in "wx":
            tests = sorted((t for t in sample if t["cue"]==cue),key=lambda t:t["task"])
            require(tuple(t["task"] for t in tests)==clause_study.desk.INDICES,"task coverage")
            groups[cue] = ["".join("C" if t["keys"][i]==cue else "S" if t["keys"][i] is None else "?"
                                   for t in tests) for i in range(3)]
        counts = Counter(k for t in sample for k,v in dict(
                elapsed=t["keys"][0]!=t["keys"][1],learning=t["keys"][1]!=t["keys"][2],
                total=t["keys"][0]!=t["keys"][2],changed=t["changed"]).items() if v)
        summary[arm] = dict(groups=groups,counts=dict(counts),signs=sum(t["signs"] for t in sample))
        print(arm,summary[arm],flush=True)
    return summary


def measure(root,directory,out):
    study = clause_study.verify(root)
    folder = root/"tests"
    meta,audit = (read(folder/f) for f in ("meta.json","audit.json"))
    require(meta["protocol"]==audit["protocol"]=="H166" and meta["completed"] and audit["replayed"]
            and meta["study"]==journal.fingerprint(root/"study.json")
            and audit["manifest_sha256"]==journal.fingerprint(folder/"meta.json"),"H166 source")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    origins = starts(directory,study)
    exe = tail_motor.verified(root.parent/"setup-H144")
    out.mkdir()
    results,peak,traces = [],0,[]
    with TemporaryDirectory(dir=out) as work:
        for i,(run,case) in enumerate(zip(meta["runs"],clause_replay.schedule(),strict=True)):
            batch = rows[i*6:i*6+6]
            clause_replay.validate(case,i,6*i,run,batch)
            seq = batch[:3]
            pair = []
            for mode in course.MODES:
                trace,mem = trial(origins[case.arm,mode],seq,exe,root,Path(work),peak)
                peak = max(peak,mem)
                pair.append(trace)
            results.append(compare(pair,seq,case,origins,folder))
            path = out/f"{i}.json.gz"
            journal.store(path,dict(trial=i,sensors=[r["sensor"] for r in seq],nets=dict(zip(course.MODES,pair))))
            traces.append(journal.fingerprint(path))
            if i%16==15:
                print(i+1,peak,flush=True)
    require(len(results)==96 and len(rows)==576,"coverage")
    return dict(protocol="H169",course=journal.fingerprint(directory/"course.json"),
                recording=audit["manifest_sha256"],source=journal.fingerprint(Path(__file__)),
                traces=traces,peak=peak,results=results,summary=summarize(results))


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("directory",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve recording")
    journal.store(args.output/"summary.json",measure(args.archive.resolve(),args.directory.resolve(),args.output))
