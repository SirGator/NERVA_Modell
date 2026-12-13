"""Online sensing. The learner receives the next limited exposure only after its motor decision."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from . import experiment as e, focus, score

SEEDS = range(6631,6663)
POLICIES = ("learned","visits","combined")
STEPS = (1,3,6,9)


def reveal(observations, actions):
    e.require(len(actions)==8 and all(a in (0,1,2) for a in actions), "invalid motor choice")
    rows = []
    for row in observations:
        context = row["cue"][0]
        rows.append(dict(context=context,value=row["cue"][1+actions[context]],
                         earlier=row["earlier"],later=row["later"]))
    return rows


def check_choice(decision, policy, visits):
    e.require(decision["visits"]==visits.tolist(),"visit counter mismatch")
    weights = np.array(decision["weights"]).reshape(416,2)
    e.require(np.all((0 <= weights) & (weights <= 1)), "weights outside bounds")
    # Compute independently from the weights on the active pair channels.
    strength = np.zeros((8,3))
    for c in range(8):
        for field in range(3):
            for value in range(8):
                cue = [c,0,0,0]
                cue[field+1] = value
                i = score.channels("coincidence",cue)[(4,8,7)[field]]
                a,b = weights[i]
                strength[c,field] += abs(a-b)
                if not visits[c,field]:
                    e.require(a==b==0.5,"unseen context-panel pair was taught")
    reference = np.zeros((8,3))
    if policy!="visits":
        reference += strength
    if policy!="learned":
        reference += 8/(1+visits)
    actual = np.asarray(decision["potentials"])
    e.require(np.max(np.abs(reference-actual))<1e-5,"unexpected drive")
    e.require(actual.argmax(1).tolist()==decision["actions"],"unexpected motor choice")


def interact(binary, policy, rounds, save=None):
    visits = np.zeros((8,3),dtype=int)
    states,exposures = [],[]
    e.require(len(rounds)==9,"expected nine rounds")
    with subprocess.Popen([binary.resolve(),"explore"],text=True,stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        try:
            print(json.dumps(dict(policy=policy)),file=proc.stdin,flush=True)
            for step in range(10):
                decision = json.loads(proc.stdout.readline())
                e.require(decision["round"]==step,"shifted decisions")
                check_choice(decision,policy,visits)
                states.append(decision)
                if save:
                    save(step,decision)
                if step==9:
                    break
                actions = decision["actions"]
                batch = reveal(rounds[step],actions)
                exposures.append(batch)
                visits[np.arange(8),actions] += 1
                print(json.dumps(batch),file=proc.stdin,flush=True)
            proc.stdin.close()
            e.require(proc.stdout.read()=="" and proc.wait()==0,"unexpected learner exit")
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
            raise
    return states, exposures


def run(binary,raw):
    digest = e.digest(binary)
    for seed in SEEDS:
        batches,_ = focus.scenes_by_round(seed,10)
        tests = [r["cue"] for r in batches[-1]]
        for policy in POLICIES:
            prefix = f"{seed}-{policy}"
            def commit(step,decision):
                e.save(raw/f"{prefix}-{step}.json",decision)
            states,exposures = interact(binary,policy,batches[:-1],commit)
            e.save(raw/f"{prefix}-lessons.json",exposures)
            # Start separate read-only circuits only after the learner exits.
            for step in STEPS:
                weights = states[step]["weights"]
                motor = focus.plan(binary,weights)
                e.save(raw/f"{prefix}-{step}-plan.json",motor)
                visible = focus.expose(tests,[motor["actions"][cue[0]] for cue in tests])
                out = focus.sense(binary,weights,visible)
                e.save(raw/f"{prefix}-{step}-out.json",out)
        e.require(e.digest(binary)==digest,"changed reader")
        print(seed,flush=True)


def evaluate(raw,out):
    tables = {}
    for seed in SEEDS:
        batches,locations = focus.scenes_by_round(seed,10)
        signs = 2*np.array([r["later"] for r in batches[-1]])-1
        for policy in POLICIES:
            def read(name):
                return json.loads((raw/f"{seed}-{policy}-{name}.json").read_bytes())
            lessons = read("lessons")
            choices = []
            for step in range(9):
                actions = read(step)["actions"]
                e.require(lessons[step]==reveal(batches[step],actions),"inconsistent teaching transcript")
                choices.append(actions)
            for step in STEPS:
                actions = read(f"{step}-plan")["actions"]
                a,b = np.asarray(read(f"{step}-out")).T
                visits = np.array(read(step)["visits"])
                e.require(np.all(visits.sum(1)==step),"unmatched viewing budget")
                tables.setdefault(f"{policy}.{step}",[]).append(dict(
                    correct=float(((b-a)*signs>0).mean()),
                    location=float(np.equal(actions,locations).mean()),
                    coverage=float((visits>0).mean()),
                    relevant=float(np.equal(choices[:step],locations).mean())))
    summary = {k:{name:float(np.mean([r[name] for r in rows])) for name in rows[0]}
               for k,rows in tables.items()}
    def scores(policy):
        return np.array([r["correct"] for r in tables[policy+".9"]])
    comparisons = {k:score.paired_effect(scores("combined")-scores(k),6663)
                   for k in ("learned","visits")}
    e.save(out/"seeds.json",tables)
    e.save(out/"report.json",dict(summary=summary,comparisons=comparisons))
    for k in POLICIES:
        print(k,summary[k+".9"])
    print(comparisons)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("binary","raw","out"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    run(args.binary,args.raw)
    evaluate(args.raw,args.out)
