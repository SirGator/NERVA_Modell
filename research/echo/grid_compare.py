"""E13. Verify both histories and all blind positions across eight time-matched conditions."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast_audit as parent, contrast_compare as scores, grid_audit as audit
from . import grid_score, marker_compare, mixed_audit, mixed_score, stop_birth
from .audit import require
from .spacing_score import relative_arrivals
from .transfer_audit import WINDOW, archive

ARMS = tuple("DCIMFNQS")
TIMES = ("0","60")
GROUPS = dict(identity="ad",trained=("x "," x","xx"),practice=audit.TRAIN,fresh=audit.FRESH,new=audit.NEW)
PAIRS = ("MN","CD","CN","IN","MC","MI","MQ","MS","MF","MB","DB","FB","NB")
LOCATIONS = {"100":"left","010":"middle","001":"right","110":"first_two","101":"spaced","011":"last_two"}


def count(test):
    """Report each of the six positions separately, and performance on all three versions."""
    result = {k:v for k,v in test.items() if k!="replies"}
    replies = test["replies"]
    result["x"] = int(replies["x"]=="a")
    for group in ("practice","fresh","new"):
        content = {}
        for cue in GROUPS[group]:
            item = cue.replace(" ","")
            correct = replies[cue]==mixed_audit.expected(cue)
            where = LOCATIONS["".join("0" if c==" " else "1" for c in cue)]
            for key in ("single" if len(item)==1 else "pair",where):
                name = group+"_"+key
                result[name] = result.get(name,0)+int(correct)
            content.setdefault(item,[]).append(correct)
        for k in ("a","d",None):
            result[group+"_"+str(k)] = sum(replies[c]==k for c in GROUPS[group])
        if group!="new":
            require(all(len(s)==3 for s in content.values()),"missing location")
            result[group+"_complete"] = sum(all(s) for s in content.values())
            result[group+"_partial"] = sum(any(s) and not all(s) for s in content.values())
        require(result[group+"_single"]+result[group+"_pair"]==test[group],"wrong totals by location")
    return result


def learning(arm,history):
    """Count 24 opportunities but only 12 first to final transitions."""
    n = audit.examples(arm,history)
    out = dict(examples=n,followed=0,markers=0,p=0,q=0,first=0,middle=0,last=0,
               corrected=0,lost=0,retried_errors=0,correct_next=0,lost_next=0,
               corrected_early=0,held=0,corrected_late=0,
               a=0,d=0,silent=0,assisted_slots=0)
    for i,cue in enumerate(audit.TRAIN):
        rows = history[5*i:5*i+5]
        for r in rows:
            out[r["sent"] or "silent"] += 1
        hits = [r["sent"]==mixed_audit.expected(cue) for r in rows]
        first,middle,last = hits[::2]
        out["first"] += first
        out["middle"] += middle
        out["last"] += last
        out["corrected"] += not first and last
        out["lost"] += first and not last
        out["corrected_early"] += not first and middle
        out["held"] += not first and middle and last
        out["corrected_late"] += not first and not middle and last
        for j in (1,3):
            r = rows[j]
            out["assisted_slots"] += hits[j]
            out["followed"] += r["example"] is not None and hits[j]
            if r["feedback"]:
                out["markers"] += 1
                out[r["feedback"]["text"]] += 1
            out["retried_errors"] += not hits[j-1]
            out["correct_next"] += not hits[j-1] and hits[j+1]
            out["lost_next"] += hits[j-1] and not hits[j+1]
    require(out["first"]+out["corrected"]-out["lost"]==out["last"]
            and out["held"]+out["corrected_late"]==out["corrected"],"inconsistent corrections")
    return out


def read_trace(folder,arm,b,original):
    data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
    require(set(data)=={"history","blind","free","delayed"} and set(b["tests"])==set(TIMES)
            and len(data["history"])==len(data["free"])==60,"incomplete branch")
    history = data["history"]
    if arm=="F":
        require(all(r=={k:v[k] for k in ("sent","noise","net")}
                    for r,v in zip(history+data["free"],original,strict=True)),
                "free branch must continue V")
        lesson = {}
    else:
        require(relative_arrivals(data["free"])==relative_arrivals(original[:60]),"different free input")
        lesson = learning(arm,history)
    require(b["examples"]==lesson.get("examples",0),"wrong number of demonstrations")
    return data,lesson


def common_baseline(lab,name,pair,base,stats):
    """Compare B directly with the same 36 stimuli from E12, including relative spike times."""
    source = lab/"12/scale"/name/stop_birth.label(*pair)
    path = source/"results.json"
    old = json.loads(path.read_text())
    case, = [c for c in json.loads((lab/"12/comparison.json").read_text())["cases"]
             if (c["seed"],c["hidden"],c["wiring"])==(stats["seed"],*pair)]
    require(journal.fingerprint(path)==case["source"] and old["initial"]==stats["initial"]
            and old["binary"]==stats["binary"],"changed E12 source")
    def index(rows):
        return {r["cue"]:(i,r) for i,r in enumerate(rows)}
    a,b = index(marker_compare.load(source/"B.json.gz",old["trace"])),index(base)
    keys = a.keys() & b.keys()
    require(keys==set(audit.BASE+audit.NEW),"wrong common tasks")
    def impulses(net):
        return [(t-net["start"],s) for t,s in net["spikes"]]
    changes = 0
    for cue in keys:
        i,x = a[cue]
        j,y = b[cue]
        require(old["screens"][cue]==stats["screens"][cue] and x["sent"]==y["sent"]
                and impulses(x["net"])==impulses(y["net"]),"different E12 stimulus or spikes")
        if x["net"]["drive"]!=y["net"]["drive"]:
            require((i==0)!=(j==0),"different readout away from the first free residual")
            changes += 1
    return dict(common=len(keys),changed_initial_drive=changes)


def verify(task):
    lab,folder,name,pair,rec,texts = task
    report = folder/"results.json"
    stats = json.loads(report.read_text())
    model,residual,sha,parent_hash,original = parent.history(lab,name,pair)
    binary = lab/"09/echo-stop"
    require(stats["initial"]==sha and stats["source"]==parent_hash and stats["binary"]==journal.fingerprint(binary)
            and (stats["seed"],stats["hidden"],stats["wiring"])==(rec.seed,*pair)
            and stats["screens"]==texts and (stats["prefix"],stats["stable"])==(rec.prefix,rec.stable)
            and set(stats["branches"])==set(ARMS),"different parent, wiring, program or image set")
    check = audit.Numerical(rec.table,binary,rec.files,texts,width=pair[0],wiring=pair[1])
    check.inspect(lab/"10/scale"/name/stop_birth.label(*pair)/"V-64.nvm",sha,model)
    view = audit.probes(rec.seed)
    base = marker_compare.load(folder/"B.json.gz",stats["trace"])
    baseline = scores.evaluate(check,model,residual,base,view,stats["baseline"],GROUPS)
    check.totals.update(common_baseline(lab,name,pair,base,stats))
    recorded = None
    if pair==parent.GUEST:
        recorded = archive(lab/"13"/name,stats["binary"])
        require(audit.schedule(*recorded)==rec.table and recorded[0]["checkpoints"]["V64"]==sha,
                "wrong guest or initial state")
        for r in recorded[1]:
            label = r["feedback"]["text"] if r["feedback"] else ""
            require(r["before"]==texts[""] and r["after"]==texts[label],"unverified marker image")
        scores.compare_live(recorded,check,"B","blind",base)
    arms = {}
    for arm in ARMS:
        b = stats["branches"][arm]
        data,lesson = read_trace(folder,arm,b,original)
        live = recorded if arm in "DCIMF" else None
        history = data["history"]
        if arm=="D":
            first = history[0]
        if arm!="F":
            require(first==history[0],"unequal initial unassisted response")
        state = marker_compare.copy_state(model)
        carry = residual
        tests = {}
        for step,block,q,file,sha_key in (("0","history","blind",arm,"state"),
                                          ("60","free","delayed",arm+"-60","late")):
            phase = "free" if step=="60" or arm=="F" else "lesson"
            fields = {"sent","noise","net"} if phase=="free" else {"sent","cue","example","net","feedback"}
            for r in data[block]:
                require(set(r)==fields,"invalid training packet")
                carry = check.packet(r,state,phase,state.end+1,carry,r["sent"])
            require(state.end==(260+int(step))*WINDOW,"incorrect branch duration")
            check.inspect(folder/(file+".nvm"),b[sha_key],state)
            tests[step] = scores.evaluate(check,state,carry,data[q],view,b["tests"][step],GROUPS)
            if step=="0":
                scores.compare_live(live,check,arm,phase,history,b[sha_key])
                scores.compare_live(live,check,arm,"blind",data[q])
        arms[arm] = dict(lesson=lesson,tests=tests,choices=[r["sent"] for r in history],
                         examples=[r.get("example") for r in history])
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],source=journal.fingerprint(report),
                baseline=baseline,arms=arms,totals=check.totals)


def compare_pair(cases,pair):
    first,control = pair
    result = {t:{k:scores.pair(cases,control,t,k,treatment=first,groups=GROUPS)
                 for k in GROUPS} for t in TIMES}
    if control!="B":
        def different(key):
            return sum(x!=y for c in cases for x,y in zip(c["arms"][first][key],c["arms"][control][key],strict=True))
        result["changed_answers"] = different("choices")
        result["changed_examples"] = different("examples")
    return result


def summary(cases):
    groups = {}
    for arm in ARMS:
        blocks = [c["arms"][arm] for c in cases]
        groups[arm] = dict(lesson=scores.total(b["lesson"] for b in blocks),
                           dose=Counter(str(b["lesson"].get("examples",0)) for b in blocks),
                           tests={t:scores.total(count(b["tests"][t]) for b in blocks) for t in TIMES})
    return dict(networks=len(cases),baseline=scores.total(count(c["baseline"]) for c in cases),
                groups=groups,pairs={k:compare_pair(cases,k) for k in PAIRS})


def compare(lab,dest,jobs):
    require(1<=jobs<=8,"invalid parallelism")
    tasks = []
    with TemporaryDirectory() as work:
        for name in mixed_score.NAMES:
            rec,texts,_ = grid_score.inputs(lab,name,Path(work)/name)
            require(not tasks or tasks[0][-1]==texts,"guest images differ")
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
