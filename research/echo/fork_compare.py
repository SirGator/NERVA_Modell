"""E15. Independent analysis of order, demonstration and immediate corrections."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace

from observatory import journal
from . import contrast_compare as scores, field_audit, fork_audit as audit, fork_score
from . import marker_compare, mixed_audit, mixed_score, span_audit, span_compare as previous
from .audit import require
from .spacing_score import relative_arrivals
from .transfer_audit import WINDOW, archive

GROUPS = dict(identity="ad",practice=audit.TRAIN,fresh=audit.FRESH)
ARMS = tuple(audit.PARENT)
DELAY = audit.DELAY
ORDER = (("AB","BA"),("Ab","bA"),("aB","Ba"),("ab","ba"))
MATCH = (("A","Ab"),("Ab","AB"),("A","AB"),("B","Ba"),("Ba","BA"),("B","BA"),
         ("a","A"),("b","B"),("ab","Ab"),("ab","aB"),("ba","Ba"),("ba","bA"),
         ("aa","U"),("bb","V"),("Z","K"),("K","F"),("F","AB"),("F","BA"))


def count(test):
    return previous.count(test,audit.FRESH)


def changes(before,after):
    return previous.changes(before,after,audit.FRESH)


def evaluate(check,state,carry,rows,view,stats):
    require([r["cue"] for r in rows]==view,"wrong blind order")
    for j,r in enumerate(rows):
        require(set(r)=={"net","sent","cue"},"unexpected blind packet")
        check.packet(r,state,"blind",state.end+1+j*WINDOW,carry if j==0 else [],r["sent"])
    replies = {r["cue"]:r["sent"] for r in rows}
    totals = {k:sum(replies[c]==mixed_audit.expected(c) for c in cues) for k,cues in GROUPS.items()}
    result = dict(replies=replies,silent=sum(v is None for v in replies.values()),**totals)
    require(result==stats,"wrong score or response")
    return result


def initial(check,source,sha,rec,origin):
    """Include the last free current and pending weight updates. Report the 32 earlier windows separately."""
    prior = json.loads((source.parent/"results.json").read_text())
    require(journal.fingerprint(source.parent/"results.json")==origin and prior["initial"]==sha,
            "wrong calibration")
    free = marker_compare.load(source.parent/"base.json.gz",prior["calibration"])
    require(len(free)==32,"incomplete calibration")
    state = field_audit.Plasticity()
    carry = previous.advance(check,state,[],free,"free")
    check.inspect(source,sha,state)
    check.totals.clear()
    check.totals["calibration"] = 32
    demo = marker_compare.load(source.parent/"D.json.gz",prior["branches"]["D"]["trace"])["history"]
    span_audit.examples("D",demo)
    return state,carry,demo[:6]


def check_early(lab,name,pair,arm,digest):
    """Steps 5 and 6 must reproduce the pre-existing E14a checkpoints exactly."""
    n = 5 if arm=="A" else 6
    if pair==audit.GUEST:
        path = lab/"14/peak"/name/f"D{n}/early.nvm"
    else:
        path = lab/"14/recheck"/name/fork_score.label(*pair)/f"D{n}.nvm"
    require(journal.fingerprint(path)==digest,"E14a early state differs")


def verify(task):
    lab,folder,name,pair,rec,texts = task
    report = folder/"results.json"
    stats = json.loads(report.read_text())
    source,sha,origin = rec.parents[pair]
    require(stats["binary"]==journal.fingerprint(rec.binary)
            and (stats["seed"],stats["layout"],stats["hidden"],stats["wiring"])==(rec.seed,rec.layout,*pair)
            and stats["screens"]==texts and (stats["journal"],stats["stable"])==(rec.journal,rec.stable)
            and stats["initial"]==sha and stats["source"]==origin and set(stats["branches"])==set(ARMS),
            "different run, parent or images")
    check = span_audit.Numerical(rec.table,rec.binary,rec.files,texts,width=pair[0],wiring=pair[1])
    model,carry,early = initial(check,source,sha,rec,origin)
    states = {"base":(model,carry)}
    view = audit.probes(rec.seed)
    base = marker_compare.load(folder/"Z.json.gz",stats["trace"])
    baseline = evaluate(check,model,carry,base,view,stats["baseline"])
    arms,noise,observations = {},None,audit.Exposures()
    for arm,parent in audit.PARENT.items():
        b = stats["branches"][arm]
        data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        wait = arm in DELAY
        require(set(data)==({"history","blind","free","delayed"} if wait else {"history","blind"})
                and set(b["tests"])==({"0","60"} if wait else {"0"}),"invalid branch")
        history = data["history"]
        if arm=="F":
            require(len(history)==2 and relative_arrivals(history)==noise[:2],"different free control")
            examples = 0
        else:
            examples = observations.validate(arm,history)
        require(b["examples"]==examples,"different number of examples")
        if arm in ("K","A","AB"):
            require(history=={"K":early[:4],"A":early[4:5],"AB":early[5:]}[arm],"wrong E14 path")
        if arm in ("A","AB"):
            check_early(lab,name,pair,arm,b["state"])
        snapshot,residual = states[parent]
        state = marker_compare.copy_state(snapshot)
        phase = "free" if arm=="F" else "lesson"
        residual = previous.advance(check,state,residual,history,phase)
        end = {"K":36,"A":37,"B":37,"a":37,"b":37}.get(arm,38)
        require(state.end==end*WINDOW,"incorrect branch time")
        graph = check.inspect(folder/(arm+".nvm"),b["state"],state)
        if arm in ("K","A","B","a","b"):
            states[arm] = state,residual
        tests = {"0":evaluate(check,state,residual,data["blind"],view,b["tests"]["0"])}
        if wait:
            require(len(data["free"])==60,"wrong delay")
            background = relative_arrivals(data["free"])
            if noise is None:
                noise = background
            require(background==noise,"different free background")
            residual = previous.advance(check,state,residual,data["free"],"free")
            check.inspect(folder/(arm+"-60.nvm"),b["late"],state)
            tests["60"] = evaluate(check,state,residual,data["delayed"],view,b["tests"]["60"])
        arms[arm] = dict(tests=tests,state=b["state"],examples=examples,plastic=graph["plastic"],
                         actions=[r["sent"] for r in history],activity=previous.activity(history))
        if arm in ("U","V") and not examples:
            control = "aa" if arm=="U" else "bb"
            other = stats["branches"][control]
            require(b["trace"]==other["trace"] and b["state"]==other["state"] and b["late"]==other["late"],
                    "unassisted repeat differs from control")
    require((check.totals["free"],check.totals["lesson"],check.totals["blind"],check.totals["graphs"])
            ==(362,20,1100,24),"missing windows or checkpoints")
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],source=journal.fingerprint(report),
                baseline=baseline,arms=arms,totals=check.totals)


def live(lab,dest,name,rec,texts):
    """Only compare completed guest recordings, never require a partial recording for a result."""
    path = lab/"15"/name
    physical = archive(path,journal.fingerprint(rec.binary))
    meta,rows = physical
    require(audit.schedule(meta,rows)==rec.table and audit.stable(path,meta,rows,audit.ancestry(lab,name,meta))==texts,
            "wrong guest or screens")
    folder = dest/name/fork_score.label(*audit.GUEST)
    stats = json.loads((folder/"results.json").read_text())
    require(stats["initial"]==meta["checkpoints"]["base"]==journal.fingerprint(path/"base.nvm"),
            "wrong guest state")
    check = SimpleNamespace(texts=texts,totals=Counter())
    base = marker_compare.load(folder/"Z.json.gz",stats["trace"])
    scores.compare_live(physical,check,"Z","blind",base)
    for arm in ARMS:
        b = stats["branches"][arm]
        data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        scores.compare_live(physical,check,arm,"free" if arm=="F" else "lesson",data["history"],b["state"])
        scores.compare_live(physical,check,arm,"blind",data["blind"])
        require(journal.fingerprint(path/(arm+".nvm"))==b["state"],"changed recording checkpoint")
    require(check.totals["live"]==858,"partial recording")
    return dict(windows=check.totals["live"],journal=meta["hashes"]["journal.jsonl"])


def collect(lab,dest,jobs,timeout):
    require(1<=jobs<=6,"invalid parallelism")
    tasks,data = [],{}
    deadline = time.monotonic()+timeout
    with TemporaryDirectory() as work:
        for name in mixed_score.NAMES:
            rec,texts = data[name] = fork_score.inputs(lab,name,Path(work)/name)
            require(not tasks or tasks[0][-1]==texts,"guest images differ")
            for n in reversed(previous.WIDTHS):
                for w in (101,102,103):
                    tasks.append((lab,dest/name/f"n{n}-s{w}",name,(n,w),rec,texts))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = previous.submit(pool,tasks,timeout,worker=verify)
        while not all(json.loads((lab/"15"/n/"meta.json").read_text()).get("completed") for n in data):
            require(time.monotonic()<deadline,"missing final guest recording")
            time.sleep(3)
        recordings = {n:live(lab,dest,n,*data[n]) for n in data}
    return cases,recordings


def result(case,key,t="0"):
    return case["baseline"] if key=="Z" else case["arms"][key]["tests"][t]


def contrasts(points):
    """E15 Lean contrasts. Positive order gaps favor the single-letter task last."""
    def delta(start,end):
        return points[end]-points[start]
    both,single,pair,neither = (delta(a,b) for a,b in ORDER)
    joint = both-single-pair+neither
    first = delta("A","B")
    task = delta("B","Ba")-delta("A","Ab")
    example = delta("Ba","BA")-delta("Ab","AB")
    require(both==first+task+example,"order contrast does not telescope")
    return dict(both=both,single=single,pair=pair,neither=neither,joint=joint,
                first=first,task=task,example=example)


def intervention(case,arm):
    require(arm in ("U","V"),"unknown correction")
    key,cue = ("a",audit.TRAIN[4]) if arm=="U" else ("b",audit.TRAIN[5])
    correct = mixed_audit.expected(cue)
    def action(label):
        answer, = case["arms"][label]["actions"]
        return answer==correct
    error = not action(key)
    require(case["arms"][arm]["examples"]==int(error),"wrong response-dependent dose")
    out = dict(errors=int(error),aided=int(error and action(arm)),retried_alone=int(error and action(key*2)))
    def hit(label,t):
        return result(case,label,t)["replies"][cue]==correct
    for t in ("0","60"):
        given,alone = hit(arm,t),hit(key*2,t)
        require(error or given==alone,"different unassisted repeat")
        out["corrected_"+t] = int(error and given)
        out["control_"+t] = int(error and alone)
        out["helped_"+t] = int(error and given and not alone)
        out["hurt_"+t] = int(error and alone and not given)
        out["lost_"+t] = int(not error and not given)
    out["retained"] = int(error and hit(arm,"0") and hit(arm,"60"))
    return out


def summary(cases):
    groups = {}
    for arm in ("Z",*ARMS):
        times = ("0","60") if arm in DELAY else ("0",)
        group = {t:scores.total(count(result(c,arm,t)) for c in cases) for t in times}
        if arm in DELAY:
            group["delay"] = scores.total(changes(result(c,arm),result(c,arm,"60")) for c in cases)
        if arm!="Z":
            group["activity"] = scores.total(c["arms"][arm]["activity"] for c in cases)
            group["dose"] = sum(c["arms"][arm]["examples"] for c in cases)
        groups[arm] = group
    paired = {}
    for a,b in ORDER+MATCH:
        times = ("0","60") if a in DELAY and b in DELAY else ("0",)
        paired[a+"_to_"+b] = {t:scores.total(changes(result(c,a,t),result(c,b,t)) for c in cases) for t in times}
    points = [{a:count(result(c,a))["points"] for a in ARMS} for c in cases]
    totals = scores.total(contrasts(p) for p in points)
    require(totals["both"]==paired["AB_to_BA"]["0"]["net"],"incorrect primary contrast")
    feedback = {a:scores.total(intervention(c,a) for c in cases) for a in ("U","V")}
    return dict(networks=len(cases),groups=groups,paired=paired,contrasts=totals,feedback=feedback)


def report(cases,recordings):
    keys = {(seed,n,w) for seed in (7811,7813) for n in previous.WIDTHS for w in (101,102,103)}
    require({(c["seed"],c["hidden"],c["wiring"]) for c in cases}==keys and len(cases)==24,
            "incomplete network set")
    return dict(recordings=recordings,totals=scores.total(c["totals"] for c in cases),overall=summary(cases),
                by_size={n:summary([c for c in cases if c["hidden"]==n]) for n in previous.WIDTHS},
                by_guest={s:summary([c for c in cases if c["seed"]==s]) for s in (7811,7813)},cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--jobs",type=int,default=3)
    parser.add_argument("--wait",type=int,default=0,help="Seconds to wait for completed runs")
    args = parser.parse_args()
    os.umask(0o077)
    data = report(*collect(args.lab.resolve(),args.dest.resolve(),args.jobs,args.wait))
    with args.out.open("x") as stream:
        print(journal.compact(data),file=stream)
    print(data["totals"],data["overall"]["contrasts"])
