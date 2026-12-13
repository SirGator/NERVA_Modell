"""Probe invariance to changes in the two irrelevant input groups."""
import argparse
import itertools
import json
from pathlib import Path
import random
import subprocess

import numpy as np

from . import experiment as e, score

SEEDS = range(6481, 6513)
TASKS = ("single", "xor")
CONDITIONS = (("direct","quarter"), ("duplicate","quarter"),
              ("coincidence","quarter"), ("coincidence","fast_pairs"),
              ("coincidence","slow_pairs"))


def make(seed, task):
    e.require(task in TASKS, "unknown task")
    rng = random.Random(seed)
    i,j,k,l = rng.sample(range(4),4)
    u,v = (rng.sample([0,1]*4,8) for _ in range(2))
    train, test, targets = [], [], []
    for a,b in itertools.product(range(8),repeat=2):
        trial = [0]*4
        trial[i],trial[j] = a,b
        old, fresh = rng.sample(range(64),2)
        trial[k],trial[l] = divmod(old,8)
        train.append(tuple(trial))
        trial[k],trial[l] = divmod(fresh,8)
        test.append(tuple(trial))
        targets.append(u[a] ^ (v[b] if task == "xor" else 0))
    observations = []
    for _ in range(4):
        for n in rng.sample(range(64),64):
            observations.append(dict(cue=train[n],earlier=1-targets[n],later=targets[n]))
    e.require(len(set(train+test)) == 128 and sum(targets) == 32, "invalid split")
    return dict(blocks=[observations], probes=train+test),targets


def run(binary, raw):
    h = e.digest(binary)
    for seed in SEEDS:
        for task in TASKS:
            data,_ = make(seed, task)
            e.save(raw/f"{seed}-{task}-events.json", data)
            request = "".join(json.dumps(dict(**data,input=x,rate=y))+"\n" for x,y in CONDITIONS)
            output = subprocess.check_output([binary.resolve(),"plastic"], input=request, text=True)
            for (layout,rate),line in zip(CONDITIONS,output.splitlines(),strict=True):
                e.save(raw/f"{seed}-{task}-{layout}-{rate}.json",json.loads(line))
        e.require(e.digest(binary)==h, "changed binary")
        print(seed, flush=True)


def record(source, label, layout, data):
    block, = data["blocks"]
    e.require(block["seen"]==256, "incomplete training")
    signals = np.array(block["potentials"])
    weights = np.array(block["weights"]).reshape(-1,2)
    active = [score.channels(layout,cue) for cue in source["probes"]]
    error = float(np.max(np.abs(weights[active].sum(1)-signals)))
    e.require(error<1e-5 and signals.shape==(128,2), "unexpected activations")
    signs = 2*np.array(label)-1
    margins = (signals[:,1]-signals[:,0]).reshape(2,64)
    old,new = ((margins*signs)>0).mean(1)
    return dict(old=float(old), new=float(new), ties=int((margins==0).sum()), error=error)


def evaluate(raw, out):
    tables,summary = {},{}
    for seed in SEEDS:
        for task in TASKS:
            source, labels = make(seed,task)
            events = json.loads((raw/f"{seed}-{task}-events.json").read_bytes())
            e.require(json.loads(json.dumps(source))==events, "shifted exposure")
            for layout,rate in CONDITIONS:
                data = json.loads((raw/f"{seed}-{task}-{layout}-{rate}.json").read_bytes())
                tables.setdefault(f"{task}.{layout}.{rate}",[]).append(record(source,labels,layout,data))
    for name,rows in tables.items():
        summary[name] = dict(old=float(np.mean([r["old"] for r in rows])),
                             new=float(np.mean([r["new"] for r in rows])),
                             ties=sum(r["ties"] for r in rows), error=max(r["error"] for r in rows))
        print(name, *(round(summary[name][k]*100,2) for k in ("old","new")))
    effects = {}
    for task in TASKS:
        def held(rate):
            return np.array([r["new"] for r in tables[f"{task}.coincidence.{rate}"]])
        effects[task] = held("fast_pairs")-held("quarter")
    effects["xor_minus_single"] = effects["xor"]-effects["single"]
    results = {k:score.paired_effect(v,6513) for k,v in effects.items()}
    e.save(out/"seeds.json",tables)
    e.save(out/"report.json", dict(summary=summary,comparisons=results))
    print(results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("binary","raw","out"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    run(args.binary,args.raw)
    evaluate(args.raw,args.out)
