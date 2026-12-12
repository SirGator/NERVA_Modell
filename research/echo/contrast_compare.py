"""E11. Compare transfer, not just totals, after independently verifying the 18 branch trees."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast_audit as audit, contrast_score, marker_compare, mixed_audit, mixed_score
from . import stop_audit, stop_birth
from .audit import require
from .spacing_score import relative_arrivals
from .transfer_audit import WINDOW, archive

ARMS = ("A","D","U","F","R","P")
TIMES = ("0","64")
GROUPS = dict(identity="ad",trained=("x "," x","xx"),new=stop_audit.FRESH,
              practice=audit.TRAIN,fresh=audit.FRESH)


def assess(replies,groups=GROUPS):
    displays = {"x"," ","  "}.union(*groups.values())
    require(set(replies)==displays and all(v in ("a","d",None) for v in replies.values()),
            "incomplete answers or invalid response")
    scores = {k:sum(replies[c]==mixed_audit.expected(c) for c in cues) for k,cues in groups.items()}
    return dict(replies=replies,silent=sum(v is None for v in replies.values()),**scores)


def counts(result,groups=GROUPS):
    replies = result["replies"]
    stats = {k:v for k,v in result.items() if k!="replies"}
    for key in ("fresh","new","practice"):
        for bucket in ("single","double","mixed"):
            stats[key+"_"+bucket] = 0
        for c in groups[key]:
            category = "single" if len(c.strip())==1 else "double" if c[0]==c[-1] else "mixed"
            stats[key+"_"+category] += int(replies[c]==mixed_audit.expected(c))
    for k in ("a","d",None):
        stats["fresh_"+str(k)] = sum(replies[c]==k for c in audit.FRESH)
    return stats


def evaluate(check,model,carry,rows,view,stats,groups=GROUPS):
    require([r["cue"] for r in rows]==view,"incorrect blind sequence")
    for j,r in enumerate(rows):
        require(set(r)=={"net","sent","cue"},"unexpected blind packet")
        check.packet(r,model,"blind",model.end+1+j*WINDOW,carry if j==0 else [],r["sent"])
    result = assess({r["cue"]:r["sent"] for r in rows},groups)
    require(result==stats,"wrong score or response")
    return result


def compare_live(live,check,arm,phase,items,digest=None):
    if live is None or arm in ("R","P"):
        return
    meta,rows = live
    physical = [row for row in rows if (row["arm"],row["phase"])==(arm,phase)]
    require(len(items)==len(physical),"different live length")
    for record,actual in zip(items,physical,strict=True):
        require(all(actual[k]==v for k,v in record.items()),"different live decision, noise or neural record")
        cue = record.get("cue","")
        require(check.texts[cue]==actual["stimulus"] and check.texts[record["sent"] or ""]==actual["answer"]
                and check.texts[cue+(record.get("example") or "")]==actual["demonstration"],"different guest image")
    if digest is not None:
        require(digest==meta["checkpoints"][arm],"live checkpoint differs")
    check.totals["live"] += len(items)


def application(rows):
    if not rows:
        return {}
    counts = dict(first=0,last=0,corrected=0,lost=0,demo_hits=0,examples=0,examples_a=0)
    for i,cue in enumerate(audit.TRAIN):
        group = rows[7*i:7*i+7]
        first,last = [r["sent"]==mixed_audit.expected(cue) for r in (group[0],group[-1])]
        counts["first"] += first
        counts["last"] += last
        counts["corrected"] += int(last and not first)
        counts["lost"] += int(first and not last)
        for r in group[1:6]:
            if r["example"]:
                counts["examples"] += 1
                counts["examples_a"] += int(r["example"]=="a")
                counts["demo_hits"] += int(r["example"]==r["sent"])
    return counts


def verify(task):
    lab,folder,name,pair,rec,texts = task
    report = folder/"results.json"
    stats = json.loads(report.read_text())
    model,residual,sha,parent,original = audit.history(lab,name,pair)
    binary = lab/"09/echo-stop"
    require(stats["initial"]==sha and stats["source"]==parent and stats["binary"]==journal.fingerprint(binary)
            and (stats["seed"],stats["hidden"],stats["wiring"])==(rec.seed,*pair)
            and stats["screens"]==texts and (stats["prefix"],stats["stable"])==(rec.prefix,rec.stable)
            and set(stats["branches"])==set(ARMS),"changed parent, population or image source")
    check = audit.Numerical(rec.table,binary,rec.files,texts,width=pair[0],wiring=pair[1])
    check.inspect(lab/"10/scale"/name/stop_birth.label(*pair)/"V-64.nvm",sha,model)
    view = audit.probes(rec.seed)
    base = marker_compare.load(folder/"B.json.gz",stats["trace"])
    baseline = evaluate(check,model,residual,base,view,stats["baseline"])
    recorded = None
    if pair==audit.GUEST:
        recorded = archive(lab/"11"/name,stats["binary"])
        require(audit.schedule(*recorded)==rec.table and recorded[0]["checkpoints"]["V64"]==sha,
                "wrong recording")
        compare_live(recorded,check,"B","blind",base)
    arms = {}
    for arm in ARMS:
        b = stats["branches"][arm]
        data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        require(set(data)=={"history","blind","free","delayed"} and set(b["tests"])==set(TIMES)
                and len(data["history"])==56 and len(data["free"])==64,"incomplete branch")
        history = data["history"]
        if arm=="F":
            require(all(r=={k:v[k] for k in ("sent","noise","net")}
                        for r,v in zip(history+data["free"],original,strict=True)),
                    "exploration must continue V")
            mask = []
        else:
            require(relative_arrivals(data["free"])==relative_arrivals(original[:64]),"different background")
            mask = audit.examples(arm,history,arms["A"]["mask"] if arm in ("R","P") else None)
        require(mask==b["mask"] and all(type(v) is bool for v in b["mask"])
                and b["examples"]==sum(mask)*5,"incorrect intervention mask or dose")
        if arm in ("R","P") and mask==arms["A"]["mask"]:
            require(b==stats["branches"]["A"],"same examples gave different states")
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
            tests[step] = evaluate(check,state,carry,data[q],view,b["tests"][step])
            if step=="0":
                compare_live(recorded,check,arm,phase,history,b[sha_key])
                compare_live(recorded,check,arm,"blind",data[q])
        arms[arm] = dict(mask=mask,lesson=application(history if arm!="F" else []),tests=tests)
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],source=journal.fingerprint(report),
                baseline=baseline,arms=arms,totals=check.totals)


def result(case,arm,time):
    return case["baseline"] if arm=="B" else case["arms"][arm]["tests"][time]


def pair(cases,control,time,group="fresh",*,treatment="A",groups=GROUPS):
    """Gains and losses are always per image and wiring, in the direction control to treatment."""
    wins = ties = losses = 0
    cells = dict(gained=0,lost=0,both=0,neither=0)
    switches = 0
    for case in cases:
        other = result(case,control,time)
        adaptive = result(case,treatment,time)
        delta = adaptive[group]-other[group]
        wins += delta>0
        ties += delta==0
        losses += delta<0
        for cue in groups[group]:
            before = other["replies"][cue]
            after = adaptive["replies"][cue]
            switches += before!=after
            expected = mixed_audit.expected(cue)
            if before==expected:
                key = "both" if after==expected else "lost"
            else:
                key = "gained" if after==expected else "neither"
            cells[key] += 1
    return dict(wins=wins,ties=ties,losses=losses,**cells,switches=switches)


def total(records):
    # Keep zero counts so that failed corrections and silent responses remain explicit.
    data = Counter()
    for item in records:
        data.update(item)
    return dict(data)


def summary(cases):
    groups = {}
    for arm in ARMS:
        plans = [c["arms"][arm] for c in cases]
        item = dict(lesson=total(p["lesson"] for p in plans),
                    tests={t:total(counts(p["tests"][t]) for p in plans) for t in TIMES})
        if arm in ("R","P"):
            distinct = [c for c in cases if c["arms"]["A"]["mask"]!=c["arms"][arm]["mask"]]
            item.update(different_plans=len(distinct),
                        different_only={t:pair(distinct,arm,t) for t in TIMES})
        groups[arm] = item
    return dict(networks=len(cases),baseline=total(counts(c["baseline"]) for c in cases),groups=groups,
                pairs={a:{t:{k:pair(cases,a,t,k) for k in GROUPS} for t in TIMES}
                       for a in ("B","U","D","R","P","F")})


def compare(lab,dest,jobs):
    require(1<=jobs<=8,"invalid parallelism")
    tasks = []
    with TemporaryDirectory() as work:
        for name in mixed_score.NAMES:
            rec,texts,_ = contrast_score.inputs(lab,name,Path(work)/name)
            require(not tasks or tasks[0][-1]==texts,"different guest screens")
            for pair_id in reversed(stop_birth.PAIRS):
                folder = dest/name/stop_birth.label(*pair_id)
                tasks.append((lab,folder,name,pair_id,rec,texts))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(verify,tasks))
    return dict(totals=total(c["totals"] for c in cases),overall=summary(cases),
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
