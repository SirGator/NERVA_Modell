"""H188. Replay the predeclared local confirmation experiment on audited H186 data."""
import argparse
from functools import lru_cache
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import confirmation as rule, spacing_study as lab, tail_motor, terminal_audit as k
from . import passive_motor, wait_intervention as motor
from .audit import require
from .letter_optics import sensor
from .local_check import history
from .local_pattern import patterns
from .long_audit import checked_lines
from .order_replay import memory
from .repeat_lesson import image, same


def count(a):
    return int(np.count_nonzero(a))


def records(root, phase, study):
    folder = root/phase
    meta, audit = (k.read(folder/name) for name in ("meta.json","audit.json"))
    require(meta["protocol"] == audit["protocol"] == "H186" and meta["completed"]
            and meta["role"] == audit["role"] == phase and audit["replayed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
            and meta["lessons"] == (study["training"] if phase == "train" else
                                   journal.fingerprint(root/"train/meta.json")), "archive")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows) == audit["windows"] == (144 if phase=="train" else 288), "coverage")
    for run in meta["runs"]:
        require(run["after"] == audit["endpoints"][run["save"]]["sha256"]
                == journal.fingerprint(root/run["save"]), "endpoint hash")
    return meta["runs"],rows


def train(root, run, rows):
    """Measure events and recover complete base counters from the unmodified input."""
    old, new = root/run["old"],root/run["save"]
    require(run["old"] == "start.nvm" and run["before"] == journal.fingerprint(old)
            and len(rows) == run["count"] == 48, "lesson start")
    d = memory(old)
    model,last,_ = history(old,run["tick"])
    x = image(last)
    variants = dict(trace=rule.Trace(),single=rule.Trace(single=True))
    seen = {key:np.zeros_like(d.sxz,dtype=bool) for key in variants}
    series = []
    for r in rows:
        require(not r["sent"] and not r["executed"] and r["role"] == "observe", "teaching gate")
        current = sensor(root/"train",r).sum(2,dtype=np.int16)
        active = patterns(last,current)
        require(active == r["net"]["local"]["active"], "change pattern")
        z = (2*(model.w[:,active] > 0).sum(axis=1) > len(active)).astype(np.int64)
        obs, events = rule.learn(d,x,z,variants)
        require(obs == r["net"]["dendritic"], "reference observation")
        sample = {}
        for key,(confirmed,prior) in events.items():
            t = variants[key]
            seen[key] |= confirmed
            sample[key] = dict(events=count(confirmed),positive=count(confirmed & (t.saved > 0)),
                               delays=[count(confirmed & (prior == n)) for n in (0,2,1)],
                               live=count(t.q),strength=int(t.q.sum()))
        series.append(sample)
        x,last = image(current),current
    require(d.n == 288 and same(d,memory(new)), "reference counters")
    stats = {}
    factors = {"base":rule.weights(d)}
    for key,t in variants.items():
        events = [s[key] for s in series]
        stats[key] = dict(events=sum(s["events"] for s in events),unique=count(seen[key]),
                          positive=sum(s["positive"] for s in events),
                          delays=[sum(s["delays"][i] for s in events) for i in range(3)],
                          q=np.bincount(t.q.ravel(),minlength=9).tolist(),
                          retained=[count(t.extra(i)) for i in range(9)])
        for quiet in range(9):
            factors[key+str(quiet)] = rule.weights(d,t,quiet)
        require(np.array_equal(factors[key+"8"],factors["base"]), "incomplete washout")
    return (d,x,factors),dict(series=series,stats=stats)


@lru_cache(maxsize=64)
def feature(folder, raw, attenuated):
    rgb = sensor(folder,dict(image=raw,sensor=attenuated))
    return image(rgb.sum(2,dtype=np.int16))


def trials(root, run, rows, model, exe):
    """Compute each causal path only along the common action prefix."""
    d,previous,factors = model
    start = tail_motor.header(root/run["old"],run["before"])
    end = tail_motor.header(root/run["save"],run["after"])
    require(len(rows) == 6 and all(not r["sent"] for r in rows[:2]), "external gate")
    physical = [motor.inputs(r) for r in rows]
    fired, = physical[1]["net"]["local"]["fired"]
    states = {name:start for name in factors}
    paths = {name:dict(actions=[],currents=[],switches=[],difference=None) for name in factors}
    for i,r in enumerate(rows):
        direction = np.sign(d.n*previous-d.sx)
        reference = r["net"]["dendritic"]["current"]
        # The decoder only uses the sign. Share exact motor runs when states and signs agree.
        cache = {}
        for name,state in list(states.items()):
            values = factors[name] @ direction
            signs = values < 0
            key = (id(state),signs.tobytes())
            if name == "base":
                require(values.tolist() == [8*v for v in reference], "frozen current")
                following,choice,_ = passive_motor.step(state,exe,r,reference,True)
                cache[key] = following,choice
            elif key in cache:
                following,choice = cache[key]
            else:
                following,_,choice = motor.dendrite.motor_window(state,exe,physical[i],values.tolist())
                cache[key] = following,choice
            record = paths[name]
            record["actions"].append(choice)
            record["currents"].append(int(values[fired]))
            record["switches"].append(count(signs != (np.asarray(reference) < 0)))
            if i >= 2 and ([choice] if choice else []) != r["sent"]:
                require(name != "base", "reference decision")
                record["difference"] = i
                del states[name]
            else:
                states[name] = following
        previous = feature(root/"tests",r["image"],r["sensor"])
    require(tail_motor.m.same_state(states["base"],end) and paths["base"] == paths["trace8"]
            == paths["single8"], "motor endpoint or washout")
    return paths


def summarize(results):
    output = {}
    for arm in lab.ARMS:
        group = [r for r in results if r["arm"] == arm]
        require(len(group) == 16,"arm coverage")
        measures = {}
        for mode in group[0]["paths"]:
            p = [r["paths"][mode] for r in group]
            expected = [r["cue"] if r["task"]%2 == 0 else None for r in group]
            first = [v["actions"][2] for v in p]
            matched = [a == b for a,b in zip(first,expected,strict=True)]
            measures[mode] = dict(first=first,correct=sum(matched),
                                  copy=sum(m and bool(v) for m,v in zip(matched,expected,strict=True)),
                                  changed=sum(v["difference"] == 2 for v in p),
                                  diverged=sum(v["difference"] is not None for v in p),
                                  sign_switches=sum(v["switches"][1] for v in p),
                                  shown_switches=sum((v["currents"][1]<0) != (r["paths"]["base"]["currents"][1]<0)
                                                     for v,r in zip(p,group,strict=True)))
        output[arm] = measures
    return output


def measure(root):
    study = lab.verify(root)
    models,training = {},{}
    runs,rows = records(root,"train",study)
    for i,(arm,run) in enumerate(zip(lab.ARMS,runs,strict=True)):
        require(run["arm"] == arm and run["first"] == 48*i,"training order")
        models[arm],training[arm] = train(root,run,rows[48*i:48*i+48])
        print(arm,training[arm]["stats"],flush=True)
    exe = tail_motor.verified(root.parent/"setup-H144")
    runs,rows = records(root,"tests",study)
    results = []
    for i,(run,case) in enumerate(zip(runs,lab.schedule(),strict=True)):
        require((run["old"],run["before"],run["tick"],run["binary"]) == lab.origin(root,study,"tests",case.arm)
                and run["first"] == 6*i and run["count"] == 6, "frozen origin")
        batch = rows[6*i:6*i+6]
        motor.duration_replay.validate(case,i,6*i,run,batch)
        paths = trials(root,run,batch,models[case.arm],exe)
        results.append(dict(trial=i,arm=case.arm,cue=case.cue,task=case.task,paths=paths))
    sources = (Path(__file__),Path(rule.__file__),Path(motor.__file__),Path(__file__).with_name("H188.md"))
    return dict(protocol="H188",archive="H186",training=training,results=results,summary=summarize(results),
                motor=tail_motor.receipt(exe.parent),sources={p.name:journal.fingerprint(p) for p in sources},
                inputs={v:journal.fingerprint(root/v) for v in ("study.json","train/audit.json","tests/audit.json")})


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root = args.archive.resolve()
    require(not args.output.resolve().is_relative_to(root) and not args.output.exists(), "preserve archive")
    result = measure(root)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    data = journal.compact(result)
    with args.output.open("x") as stream:
        stream.write(data)
    for arm,values in result["summary"].items():
        for key in ("base","trace0","single0"):
            print(arm,key,values[key])
    print(journal.fingerprint(args.output))
