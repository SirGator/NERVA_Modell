"""Matched disturbances in the temporal associations, with clean held-out observations."""
import argparse
import copy
import json
from pathlib import Path
import random

import numpy as np

from . import experiment as e, focus, score

SEEDS = range(6581,6613)
FLIPS = (0,2,4,8)


def distort(data, seed, count):
    task = copy.deepcopy(data)
    rows = sum(task["blocks"], [])
    rng = random.Random(90000+seed)
    for c in range(8):
        groups = [[r for r in rows if r["cue"][0]==c and r["later"]==y] for y in range(2)]
        for group in groups:
            e.require(len(group)==16,"unexpected teaching balance")
            for r in rng.sample(group,len(group))[:count]:
                r["earlier"],r["later"] = r["later"],r["earlier"]
    task["blocks"] = [rows]
    return task


def run(binary,raw):
    digest = e.digest(binary)
    for seed in SEEDS:
        clean,tests,_ = focus.environment(seed)
        scenes = [r["cue"] for r in tests]
        for count in FLIPS:
            prefix = f"{seed}-{count}"
            task = dict(rate="fast_pairs",**distort(clean,seed,count))
            e.save(raw/f"{prefix}-events.json",task)
            lessons = focus.call(binary,"plastic",task)
            block, = lessons["blocks"]
            e.require(block["seen"]==256,"missing observations")
            w = block["weights"]
            motor = focus.plan(binary,w)
            e.save(raw/f"{prefix}-choice.json",dict(weights=w,motor=motor))
            chosen = [motor["actions"][cue[0]] for cue in scenes]
            active = focus.sense(binary,w,focus.expose(scenes,chosen))
            e.save(raw/f"{prefix}-active.json",active)
            controls = [focus.expose(scenes,[i]*64) for i in range(3)]
            controls.append([dict(context=c[0],fields=c[1:]) for c in scenes])
            readings = focus.sense(binary,w,sum(controls,[]))
            e.save(raw/f"{prefix}-panels.json",[readings[64*i:64*(i+1)] for i in range(4)])
        e.require(e.digest(binary)==digest,"changed reader")
        print(seed,flush=True)


def evaluate(raw, out):
    tables = {str(n):[] for n in FLIPS}
    for seed in SEEDS:
        clean,tests,locations = focus.environment(seed)
        scenes = [r["cue"] for r in tests]
        signs = 2*np.array([r["later"] for r in tests])-1
        previous = set()
        for count in FLIPS:
            def read(name):
                return json.loads((raw/f"{seed}-{count}-{name}.json").read_bytes())
            expected = sum(clean["blocks"],[])
            changed, = read("events")["blocks"]
            flipped = set()
            for i,(before,after) in enumerate(zip(expected,changed,strict=True)):
                e.require(list(before["cue"])==after["cue"],"changed scene")
                if before["later"]!=after["later"]:
                    flipped.add(i)
            e.require(previous.issubset(flipped) and len(flipped)==16*count,"invalid disturbance")
            previous = flipped
            active = read("active")
            panels = read("panels")
            selected = read("choice")["motor"]["actions"]
            def pick(actions):
                return [panels[actions[cue[0]]][i] for i,cue in enumerate(scenes)]
            e.require(pick(selected)==active,"unmatched active choice")
            def hits(measured):
                a,b = np.array(measured).T
                return float(((b-a)*signs>0).mean())
            tables[str(count)].append(dict(active=hits(active),all=hits(panels[3]),
                location=float(np.equal(selected,locations).mean()),target=hits(pick(locations)),
                random=float(np.mean([hits(r) for r in panels[:3]]))))
    summary = {k:{name:float(np.mean([r[name] for r in rows])) for name in rows[0]}
               for k,rows in tables.items()}
    def values(k,field):
        return np.array([r[field] for r in tables[str(k)]])
    comparisons = dict(active_minus_random=score.paired_effect(values(4,"active")-values(4,"random"),6613),
                       noisy_minus_clean=score.paired_effect(values(4,"active")-values(0,"active"),6613))
    e.save(out/"seeds.json",tables)
    e.save(out/"report.json",dict(summary=summary,comparisons=comparisons))
    print(summary,comparisons)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("binary","raw","out"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    run(args.binary,args.raw)
    evaluate(args.raw,args.out)
