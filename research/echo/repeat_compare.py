"""E9e. Independent trace checks and paired estimates for the 26 prior E9b learners."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import field, field_audit, field_score, marker_compare, mixed_audit, mixed_score
from . import repeat_audit, repeat_score
from .audit import require
from .transfer_audit import WINDOW, archive

STEPS = ("0","32","128","512")


def correct(test):
    return {s for s in repeat_score.TRAINED if test["replies"][s]==mixed_audit.expected(s)}


def change(before,tests):
    """Report partial gains and losses even if their net count is zero."""
    origin = correct(before)
    hits = [correct(tests[step]) for step in STEPS]
    stable = set.intersection(*hits)
    return dict(pre=len(origin),post=len(hits[0]),gained=sorted(hits[0]-origin),
                lost=sorted(origin-hits[0]),stable=len(stable),newly_stable=sorted(stable-origin),
                dropped=sorted(hits[0]-stable),direct=[len(h) for h in hits],
                new=[tests[k]["new"] for k in STEPS],base_new=before["new"],
                old=[tests[k]["hits"]["previous"] for k in STEPS],
                own=[tests[k]["hits"]["own"] for k in STEPS])


def practice(plan,history):
    require(len(plan)==len(history)==48,"incomplete lesson")
    trials = []
    for role,observed in zip(plan,history,strict=True):
        require(all(role[k]==observed[k] for k in ("j","cue","feedback","example","expected")),
                "different teacher schedule")
        trials.append(dict(j=role["j"],cue=role["cue"],role=role["role"],count=role["count"],
                           right=role["expected"]==observed["sent"]))
    out = {}
    for kind in ("first","example","retry"):
        subset = [r for r in trials if r["role"]==kind]
        out[kind] = dict(count=len(subset),right=sum(r["right"] for r in subset))
    first = {}
    later = {}
    for cue in repeat_score.TRAINED:
        hits = [r for r in trials if r["cue"]==cue and r["role"]=="retry" and r["count"] and r["right"]]
        first[cue] = hits[0]["j"]+1 if hits else None
        if hits:
            visits = [r for r in trials if r["cue"]==cue and r["role"]=="first" and r["j"]>hits[0]["j"]]
            later[cue] = dict(count=len(visits),right=sum(r["right"] for r in visits))
    return dict(out,first_success=first,later=later)


def initial(root,name,pair,check,view):
    case = root/"scale"/name/field_score.label(*pair)
    old = json.loads((case/"results.json").read_text())
    require(old["binary"]==journal.fingerprint(root/"echo-field") and (old["hidden"],old["wiring"])==pair
            and old["journal"]==journal.fingerprint(root/name/"journal.jsonl"),"wrong E9b run")
    state = field_audit.Plasticity()
    for arm,n in (("base",32),("wrong",12),("x0",24)):
        data = field_score.load_trace(case,arm+"-learn",old["branches"][arm]["trace"])
        require(len(data)==n,"incomplete prehistory")
        for r in data:
            state.advance(r["net"])
    digest = old["checkpoints"]["x0"]
    check.inspect(case/"x0.nvm",digest,state)
    branch = old["branches"]["x0"]
    blind = field_score.load_trace(case,"x0-blind",branch["probes"]["0"])
    require([r["cue"] for r in blind]==view,"wrong baseline test order")
    for j,r in enumerate(blind):
        check.packet(r,state,"blind",state.end+1+j*WINDOW,[],cue=r["cue"])
    base = mixed_score.scores({r["cue"]:r["sent"] for r in blind})
    require(base==branch["tests"]["0"],"incorrect prior score")
    return state,digest,base


def verify(task):
    root,folder,name,pair,seed,table,files,texts,noise = task
    path = folder/"results.json"
    data = json.loads(path.read_text())
    binary = root/"echo-delay"
    require(data["binary"]==journal.fingerprint(binary) and data["seed"]==seed and data["lead"]==1200
            and (data["hidden"],data["wiring"])==pair and tuple(data["branches"])==repeat_audit.ARMS,
            "wrong size, wiring or teaching arms")
    check = repeat_audit.Numerical(table,binary,files,texts,*pair)
    view = mixed_audit.probes(seed)
    state,digest,base = initial(root,name,pair,check,view)
    actual = None
    if pair==repeat_score.GUEST:
        observed,actual = archive(root/"repeat"/name,data["binary"])
        require(repeat_audit.schedule(observed,actual)==table and observed["checkpoints"]["x0"]==digest
                and observed["seed"]==seed,"different physical guest")
    arms = {}
    for arm,b in data["branches"].items():
        require(b["initial"]==digest and b["baseline"]==base,"different baseline")
        model = marker_compare.copy_state(state)
        trace = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        rows = trace["history"]
        plan = repeat_audit.roles(arm,rows)
        observed_practice = practice(plan,rows)
        require(observed_practice["example"]["count"]==b["examples"],"different demonstration count")
        for r in rows:
            text = r["feedback"]["text"] if r["feedback"] else ""
            check.packet(r,model,"lesson",model.end+1,[],cue=r["cue"],text=text,example=r["example"] or "")
        graph = check.inspect(folder/(arm+".nvm"),b["state"],model)
        probes = trace["retention"][0]["blind"]
        require([r["cue"] for r in probes]==view,"wrong immediate order")
        if actual:
            learn = [r for r in actual if r["arm"]==arm and r["phase"]=="lesson"]
            require(all(all(r[k]==g[k] for k in r) for r,g in zip(rows,learn,strict=True))
                    and b["state"]==observed["checkpoints"][arm],"training differs from live guest")
            probes = [r for r in actual if r["arm"]==arm and r["phase"]=="blind"]
            check.totals.update(matched=len(learn)+len(probes))
        graphs,_ = marker_compare.retention(check,folder,arm,model,trace["retention"],b["tests"],probes,noise)
        arms[arm] = dict(practice=observed_practice,change=change(base,b["tests"]),graphs={"0":graph,**graphs})
    return dict(arms=arms,seed=seed,hidden=pair[0],wiring=pair[1],totals=check.totals,
                source=journal.fingerprint(path))


def summarize(cases):
    def group(arm):
        stats = [r["arms"][arm]["change"] for r in cases]
        return dict(n=len(stats),before=sum(s["pre"]==3 for s in stats),after=sum(s["post"]==3 for s in stats),
                    retained=sum(s["stable"]==3 for s in stats),
                    acquired=sum(s["pre"]<3 and s["post"]==3 for s in stats),
                    lost=sum(s["pre"]==3 and s["post"]<3 for s in stats),
                    gained_items=sum(len(s["gained"]) for s in stats),
                    lost_items=sum(len(s["lost"]) for s in stats),
                    examples=sum(r["arms"][arm]["practice"]["example"]["count"] for r in cases),
                    base_new=sum(s["base_new"] for s in stats),
                    **{k:[sum(s[k][i] for s in stats) for i in range(len(STEPS))]
                       for k in ("new","old","own","direct")})
    pairs = [(r["arms"]["P"]["change"],r["arms"]["R"]["change"]) for r in cases]
    def paired(value):
        diff = [value(p)-value(r) for p,r in pairs]
        return dict(better=sum(d>0 for d in diff),equal=diff.count(0),worse=sum(d<0 for d in diff),
                    total=sum(diff))
    return dict(arms={arm:group(arm) for arm in repeat_audit.ARMS},
                paired=dict(training=paired(lambda s:s["post"]),transfer=paired(lambda s:s["new"][0]),
                            retained=paired(lambda s:s["stable"]),late=paired(lambda s:s["new"][-1])))


def compare(lab,dest,jobs):
    require(1<=jobs<=8,"invalid parallelism")
    root = lab/"09"
    with TemporaryDirectory() as work:
        tasks = []
        for name in mixed_score.NAMES:
            rec,texts,_,_ = repeat_score.inputs(lab,name,Path(work)/name)
            background = marker_compare.background(root,name)
            for pair in reversed(field_score.CONDITIONS):
                path = dest/name/field_score.label(*pair)
                tasks.append((root,path,name,pair,rec.seed,rec.table,rec.files,texts,background))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(verify,tasks))
    totals = sum((c["totals"] for c in cases),Counter())
    groups = {str(n):summarize([r for r in cases if r["hidden"]==n]) for n in field.WIDTHS}
    return dict(totals=totals,overall=summarize(cases),by_size=groups,cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    result = compare(args.lab.resolve(),args.dest.resolve(),args.jobs)
    with args.out.open("x") as stream:
        print(journal.compact(result),file=stream)
    print(result["totals"])
