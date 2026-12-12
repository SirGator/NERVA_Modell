"""E12. Verify initial history, treatment order, matched demonstrations and every blind item."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast_audit as parent, contrast_compare as scores, marker_compare
from . import mixed_audit, mixed_score, stop_birth, weave_audit as audit, weave_score
from .audit import require
from .spacing_score import relative_arrivals
from .transfer_audit import WINDOW, archive

ARMS = ("I","J","H","A","F","N")
GROUPS = dict(scores.GROUPS,new=audit.NEW)
PAIRS = ("IA","HJ","JN","JI","IF","JF","HF","IB","JB","HB")


def application(history):
    """Count first and final independent attempts by task, irrespective of interleaving."""
    trials = {cue:[r for r in history if r["cue"]==cue] for cue in audit.TRAIN}
    ordered = [r for group in trials.values() for r in group]
    require(len(ordered)==len(history)==56 and all(len(group)==7 for group in trials.values()),
            "incomplete exercise visits")
    counts = scores.application(ordered)
    counts.update(a=sum(r["sent"]=="a" for r in history),d=sum(r["sent"]=="d" for r in history),
                  silent=sum(r["sent"] is None for r in history))
    return counts


def changes(j,h):
    """An adaptive opportunity is a real order contrast only if a different task was shown."""
    audit.equal_material(j,h)
    changes = [i+1 for i,(before,after) in enumerate(zip(j,h,strict=True)) if before["cue"]!=after["cue"]]
    require(not changes or (9<=changes[0]<=changes[-1]<=48),"reordered independent rounds")
    return changes


def read_trace(folder,arm,b,original):
    data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
    require(set(data)=={"history","blind","free","delayed"} and set(b["tests"])==set(scores.TIMES)
            and len(data["history"])==56 and len(data["free"])==64,"incomplete branch")
    history = data["history"]
    if arm=="F":
        require(all(r=={k:v[k] for k in ("sent","noise","net")}
                    for r,v in zip(history+data["free"],original,strict=True)),"incorrect free continuation")
        mask = []
    else:
        require(relative_arrivals(data["free"])==relative_arrivals(original[:64]),"different free input")
        mask = audit.examples(arm,history)
    require(mask==b["mask"] and all(type(v) is bool for v in b["mask"]) and b["examples"]==sum(mask)*5,
            "wrong teaching schedule")
    return data


def verify(task):
    lab,folder,name,pair_id,rec,texts = task
    report = folder/"results.json"
    stats = json.loads(report.read_text())
    model,residual,sha,parent_hash,original = parent.history(lab,name,pair_id)
    binary = lab/"09/echo-stop"
    require(stats["initial"]==sha and stats["source"]==parent_hash and stats["binary"]==journal.fingerprint(binary)
            and (stats["seed"],stats["hidden"],stats["wiring"])==(rec.seed,*pair_id)
            and stats["screens"]==texts and (stats["prefix"],stats["stable"])==(rec.prefix,rec.stable)
            and stats["control"]==rec.controls[pair_id] and set(stats["branches"])==set(ARMS),
            "different experiment, parent or image set")
    check = parent.Numerical(rec.table,binary,rec.files,texts,width=pair_id[0],wiring=pair_id[1])
    check.inspect(lab/"10/scale"/name/stop_birth.label(*pair_id)/"V-64.nvm",sha,model)
    view = audit.probes(rec.seed)
    base = marker_compare.load(folder/"B.json.gz",stats["trace"])
    weave_score.verify_control(rec,pair_id,"B",base,None)
    baseline = scores.evaluate(check,model,residual,base,view,stats["baseline"],GROUPS)
    recorded = None
    if pair_id==parent.GUEST:
        recorded = archive(lab/"12"/name,stats["binary"])
        require(audit.schedule(*recorded)==rec.table and recorded[0]["checkpoints"]["V64"]==sha,
                "wrong guest or initial state")
        scores.compare_live(recorded,check,"B","blind",base)
    arms = {}
    for arm in ARMS:
        b = stats["branches"][arm]
        data = read_trace(folder,arm,b,original)
        live = recorded if arm in ("I","J","H") else None
        if arm in ("A","F"):
            weave_score.verify_control(rec,pair_id,arm,data,b)
        history = data["history"]
        if arm=="J":
            fixed = history
        if arm=="H":
            reordered = changes(fixed,history)
            if not reordered:
                require(b==stats["branches"]["J"],"same order but different trajectories")
        state = marker_compare.copy_state(model)
        carry = residual
        tests = {}
        for step,block,q,file,sha_key in (("0","history","blind",arm,"state"),
                                          ("64","free","delayed",arm+"-64","late")):
            phase = "free" if step=="64" or arm=="F" else "lesson"
            fields = {"sent","noise","net"} if phase=="free" else {"sent","cue","example","net"}
            for r in data[block]:
                require(set(r)==fields,"invalid training packet")
                carry = check.packet(r,state,phase,state.end+1,carry,r["sent"])
            require(state.end==(256+int(step))*WINDOW,"wrong branch duration")
            check.inspect(folder/(file+".nvm"),b[sha_key],state)
            tests[step] = scores.evaluate(check,state,carry,data[q],view,b["tests"][step],GROUPS)
            if step=="0":
                scores.compare_live(live,check,arm,phase,history,b[sha_key])
                scores.compare_live(live,check,arm,"blind",data[q])
        arms[arm] = dict(mask=b["mask"],lesson=application(history) if arm!="F" else {},tests=tests,
                         choices=[r["sent"] for r in history],order=[r.get("cue") for r in history])
    return dict(seed=rec.seed,hidden=pair_id[0],wiring=pair_id[1],source=journal.fingerprint(report),
                baseline=baseline,arms=arms,totals=check.totals,reordered=reordered)


def count(item):
    result = scores.counts(item,GROUPS)
    result.update(new_a=sum(item["replies"][s]=="a" for s in audit.NEW),
                  new_d=sum(item["replies"][s]=="d" for s in audit.NEW))
    return result


def compare_pair(cases,pair):
    first,control = pair
    return {t:{k:scores.pair(cases,control,t,k,treatment=first,groups=GROUPS)
               for k in GROUPS} for t in scores.TIMES}


def summary(cases):
    groups = {}
    for arm in ARMS:
        branches = [c["arms"][arm] for c in cases]
        groups[arm] = dict(lesson=scores.total(b["lesson"] for b in branches),
                           dose=Counter(str(sum(b["mask"])*5) for b in branches),
                           tests={t:scores.total(count(b["tests"][t]) for b in branches) for t in scores.TIMES})
    changed = [c for c in cases if c["reordered"]]
    return dict(networks=len(cases),baseline=scores.total(count(c["baseline"]) for c in cases),
                groups=groups,pairs={k:compare_pair(cases,k) for k in PAIRS},
                changed=len(changed),different_positions=sum(len(c["reordered"]) for c in changed),
                changed_only=compare_pair(changed,"HJ"))


def compare(lab,dest,jobs):
    require(1<=jobs<=8,"invalid parallelism")
    tasks = []
    with TemporaryDirectory() as work:
        for name in mixed_score.NAMES:
            rec,texts,_ = weave_score.inputs(lab,name,Path(work)/name)
            require(not tasks or tasks[0][-1]==texts,"guest RGB templates differ")
            for pair in reversed(stop_birth.PAIRS):
                tasks.append((lab,dest/name/stop_birth.label(*pair),name,pair,rec,texts))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(verify,tasks))
    return dict(totals=scores.total(c["totals"] for c in cases),overall=summary(cases),
                by_size={n:summary([c for c in cases if c["hidden"]==n]) for n in (4096,16384,32768)},
                cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    data = compare(args.lab.resolve(),args.dest.resolve(),args.jobs)
    with args.out.open("x") as stream:
        print(journal.compact(data),file=stream)
    print(data["totals"])
