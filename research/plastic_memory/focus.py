"""First commit a motor choice, then expose a single panel and finally run controls."""
import argparse
import json
from pathlib import Path
import random
import subprocess

import numpy as np

from . import experiment as e, score

SEEDS = range(6531,6563)
RATES = ("fast_pairs","quarter","fast_pairs_protected")
PHASES = ("one","four")


def scenes_by_round(seed, passes):
    e.require(1 <= passes <= 10,"unexpected number of rounds")
    rng = random.Random(seed)
    places = [0]*3+[1]*3+[2]*2
    permutation = rng.sample(range(3),3)
    locations = [permutation[i] for i in rng.sample(places,len(places))]
    labels = [rng.sample([0,1]*4,8) for _ in locations]
    used = set()
    rounds = []
    for _ in range(passes):
        examples = []
        for context,place in enumerate(locations):
            while True:
                others = [rng.sample(range(8),8) for _ in range(2)]
                others.insert(place,list(range(8)))
                scenes = [(context,*row) for row in zip(*others,strict=True)]
                if not used.intersection(scenes):
                    break
            used.update(scenes)
            for scene,bit in zip(scenes,labels[context],strict=True):
                examples.append(dict(cue=scene,earlier=1-bit,later=bit))
        rng.shuffle(examples)
        rounds.append(examples)
    e.require(len(used)==64*passes,"repeated scene")
    for batch in rounds:
        for context in range(8):
            subset = [r for r in batch if r["cue"][0]==context]
            e.require(sum(r["later"] for r in subset)==4,"unbalanced answer")
            for j in (1,2,3):
                e.require(sorted(r["cue"][j] for r in subset)==list(range(8)),"frequency cue")
    return rounds, locations


def environment(seed):
    rounds, locations = scenes_by_round(seed,5)
    learning = dict(input="coincidence",blocks=[rounds[0],sum(rounds[1:4],[])],
                    probes=[[0,0,0,0]])
    return learning, rounds[4], locations


def call(binary, cmd, payload):
    raw = json.dumps(payload,allow_nan=False, separators=(",",":"))+"\n"
    return json.loads(subprocess.check_output([binary.resolve(),cmd],input=raw,text=True))


def plan(binary, weights):
    # This function has no access to the scenes, target locations, or answers.
    motor = call(binary,"look",dict(weights=weights,contexts=list(range(8))))
    values = np.asarray([m["potentials"] for m in motor])
    actions = [m["field"] for m in motor]
    e.require(values.shape==(8,3) and np.argmax(values,1).tolist()==actions,"bad actions")
    w = np.array(weights).reshape(-1,2)
    for c in range(8):
        for field in range(3):
            ids = []
            for v in range(8):
                cue = [c,0,0,0]
                cue[1+field] = v
                ids.append(score.channels("coincidence",cue)[(4,8,7)[field]])
            e.require(abs(float(np.abs(w[ids,0]-w[ids,1]).sum())-values[c,field])<1e-5,
                      "inconsistent contrast at selector")
    return dict(actions=actions,potentials=values.tolist())


def expose(rows, actions):
    result = []
    for cue,action in zip(rows,actions,strict=True):
        e.require(action in (0,1,2),"unknown panel")
        visible = [None]*3
        visible[action] = cue[1+action]
        result.append(dict(context=cue[0],fields=visible))
    return result


def sense(binary,weights,visible):
    raw = call(binary,"glimpse",dict(weights=weights,visible=visible))
    w = np.asarray(weights).reshape(-1,2)
    for scene,actual in zip(visible,raw,strict=True):
        cue = [scene["context"],*scene["fields"]]
        indices = [8*i+x for i,x in enumerate(cue) if x is not None]
        for p,(i,j) in enumerate(((0,1),(1,2),(2,3),(3,0),(0,2),(1,3))):
            if cue[i] is not None and cue[j] is not None:
                indices.append(32+64*p+8*cue[i]+cue[j])
        e.require(np.max(np.abs(w[indices].sum(0)-actual))<1e-5,"unexpected field activity")
    return raw


def run(binary,raw):
    digest = e.digest(binary)
    for seed in SEEDS:
        learning,tests,_ = environment(seed)
        scenes = [r["cue"] for r in tests]
        e.save(raw/f"{seed}-events.json",learning)
        for rate in RATES:
            data = call(binary,"plastic",dict(**learning,rate=rate))
            e.save(raw/f"{seed}-{rate}-training.json",data)
            for phase,block in zip(PHASES,data["blocks"],strict=True):
                prefix = f"{seed}-{rate}-{phase}"
                weights = block["weights"]
                motor = plan(binary,weights)
                e.save(raw/f"{prefix}-decisions.json",motor)
                choices = [motor["actions"][cue[0]] for cue in scenes]
                measured = sense(binary,weights,expose(scenes,choices))
                e.save(raw/f"{prefix}-active.json",measured)
                # The diagnostic fork has access to other panels only after the
                # active answers have been committed. No label is sent to Rust.
                controls = {str(j):expose(scenes,[j]*len(scenes)) for j in range(3)}
                controls["none"] = [dict(context=c[0],fields=[None]*3) for c in scenes]
                controls["all"] = [dict(context=c[0],fields=c[1:]) for c in scenes]
                values = sense(binary,weights,sum(controls.values(),[]))
                e.save(raw/f"{prefix}-controls.json",{
                    key:values[i*64:(i+1)*64] for i,key in enumerate(controls)})
        e.require(e.digest(binary)==digest,"binary changed")
        print(seed,flush=True)


def evaluate(raw,out):
    tables = {}
    def read(name):
        return json.loads((raw/(name+".json")).read_bytes())
    for seed in SEEDS:
        learning,rows,labels = environment(seed)
        e.require(read(f"{seed}-events")==json.loads(json.dumps(learning)), "changed teaching")
        contexts = [r["cue"][0] for r in rows]
        y = np.array([r["later"] for r in rows])
        def credit(values):
            a,b = np.asarray(values).T
            return (b-a)*(2*y-1)>0
        for rate in RATES:
            for phase in PHASES:
                name = f"{seed}-{rate}-{phase}"
                motor = read(name+"-decisions")
                choices = motor["actions"]
                static = int(np.mean(motor["potentials"],axis=0).argmax())
                seen = read(name+"-active")
                controls = read(name+"-controls")
                def select(fields):
                    return [controls[str(fields[c])][i] for i,c in enumerate(contexts)]
                e.require(select(choices)==seen, "active output differs from matched control")
                ties = sum(x.count(max(x))>1 for x in motor["potentials"])
                result = dict(location=float(np.mean(np.equal(labels,choices))),ties=ties,
                              active=float(credit(seen).mean()),
                              random=float(np.mean([credit(controls[str(i)]) for i in range(3)])),
                              fixed=float(credit(controls[str(static)]).mean()),
                              shifted=float(credit(select(choices[1:]+choices[:1])).mean()),
                              context=float(credit(controls["none"]).mean()),
                              all=float(credit(controls["all"]).mean()),
                              target=float(credit(select(labels)).mean()))
                tables.setdefault(rate+"."+phase,[]).append(result)
    summary = {k:{name:float(np.mean([r[name] for r in rows])) for name in rows[0]}
               for k,rows in tables.items()}
    def values(field,phase="four"):
        return np.array([r[field] for r in tables["fast_pairs."+phase]])
    comparisons = dict(active_minus_random=score.paired_effect(values("active")-values("random"),6563),
                       location_gain=score.paired_effect(values("location")-values("location","one"),6563))
    e.save(out/"seeds.json",tables)
    e.save(out/"report.json",dict(summary=summary,comparisons=comparisons))
    print(summary["fast_pairs.four"],comparisons)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("binary","raw","out"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    run(args.binary,args.raw)
    evaluate(args.raw,args.out)
