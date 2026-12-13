"""E14. Independently validate the 24 histories and compare choices on matched blind images."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time

from observatory import journal
from . import contrast_compare as scores, field_audit, marker_compare, mixed_audit, mixed_score
from . import span_audit as audit, span_score
from .audit import require
from .spacing_score import relative_arrivals
from .transfer_audit import WINDOW, archive

ARMS = tuple("DLHNF")
TIMES = ("0","60")
WIDTHS = (4096,32768,65536,131072)
GROUPS = dict(identity="ad",trained=("x "," x","xx"),practice=audit.TRAIN,fresh=audit.FRESH,new=audit.NEW)
PAIRS = ("LD","HN","DN","LH","LN","DH","LF","DF","HF","NF","DB","LB","HB","NB","FB")
PLACES = {"100":"left","010":"middle","001":"right","110":"first_two","101":"spaced","011":"last_two"}


def category(cue):
    letters = cue.replace(" ","")
    return "single" if len(letters)==1 else "equal" if letters[0]==letters[1] else "mixed"


def weight(cue):
    return 2 if category(cue)=="single" else 1


def count(test,items=GROUPS["fresh"]):
    """The two equally weighted contrasts share the same 12 singleton responses."""
    replies = test["replies"]
    out = {k:v for k,v in test.items() if k!="replies"}
    for cue in items:
        label = category(cue)
        spot = PLACES["".join("0" if c==" " else "1" for c in cue)]
        good = replies[cue]==mixed_audit.expected(cue)
        for key in (label,spot,label+"_"+spot):
            out[key] = out.get(key,0)+int(good)
    s,e,m = out["single"],out["equal"],out["mixed"]
    require(s+e+m==out["fresh"],"wrong fresh hits")
    out.update(same_test=s+e,mixed_test=s+m,points=2*s+e+m,
               both=int(min(s+e,s+m)>12),above_single_column=int(2*s+e+m>32),
               all_correct=int(s+e+m==36))
    for k in ("a","d",None):
        out["fresh_"+str(k)] = sum(replies[c]==k for c in items)
    return out


def correction(arm,history,tests):
    """Classify responses to each failed first attempt with and without a visible example."""
    if arm=="F":
        return {}
    result = dict(examples=audit.examples(arm,history),first=0,second=0,followed=0,errors=0,
                  recovered=0,immediate=0,later=0,retained=0,help_only=0,lost=0)
    for i,cue in enumerate(audit.TRAIN):
        correct = mixed_audit.expected(cue)
        first = history[i]["sent"]==correct
        second = history[i+12]["sent"]==correct
        immediate,later = (tests[t]["replies"][cue]==correct for t in TIMES)
        result["first"] += first
        result["second"] += second
        result["followed"] += sum(history[j]["example"] is not None and history[j]["sent"]==correct
                                  for j in (i,i+12))
        result["errors"] += not first
        result["recovered"] += not first and second
        result["immediate"] += not first and immediate
        result["later"] += not first and later
        result["retained"] += not first and immediate and later
        result["help_only"] += not first and second and not immediate and history[i+12]["example"] is not None
        result["lost"] += first and not immediate
    require(result["first"]+result["immediate"]-result["lost"]==tests["0"]["practice"] and
            (arm!="H" or result["errors"]==result["examples"]),"inconsistent correction count")
    return result


def advance(check,state,carry,rows,phase,lag=300):
    fields = {"sent","net","noise"} if phase=="free" else {"sent","net","cue","example"}
    for r in rows:
        require(set(r)==fields,"invalid training packet")
        carry = check.packet(r,state,phase,state.end+1,carry,r["sent"],gap=lag)
    return carry


def activity(history):
    nets = [r["net"] for r in history]
    return dict(spikes=sum(len(net["spikes"]) for net in nets),
                field_spikes=sum(c>=field_audit.EXTRA for net in nets for t,c in net["spikes"]),
                **{k:sum(net[k] for net in nets) for k in ("increase","decrease","formed","removed")})


def neural_pair(left,right):
    """Descriptive differences at matched indices, after independent verification."""
    require(len(left)==len(right),"unmatched intervals")
    result = dict(windows=len(left),drives=0,choices=0,spikes=0,identity=0,growth=0)
    for a,b in zip(left,right,strict=True):
        x,y = a["net"],b["net"]
        result["choices"] += a["sent"]!=b["sent"]
        result["drives"] += x["drive"]!=y["drive"]
        result["spikes"] += x["spikes"]!=y["spikes"]
        result["identity"] += sorted(c for _,c in x["spikes"])!=sorted(c for _,c in y["spikes"])
        result["growth"] += any(x[k]!=y[k] for k in ("formed","increase","decrease","removed","movement"))
    return result


def verify(task):
    lab,folder,name,pair,rec,texts = task
    report = folder/"results.json"
    stats = json.loads(report.read_text())
    require(stats["binary"]==journal.fingerprint(rec.binary)
            and (stats["seed"],stats["layout"],stats["hidden"],stats["wiring"])==(rec.seed,rec.layout,*pair)
            and stats["screens"]==texts and (stats["journal"],stats["stable"])==(rec.journal,rec.stable)
            and set(stats["branches"])==set(ARMS),"wrong run, wiring, program or image set")
    check = audit.Numerical(rec.table,rec.binary,rec.files,texts,width=pair[0],wiring=pair[1])
    model = field_audit.Plasticity()
    initial = marker_compare.load(folder/"base.json.gz",stats["calibration"])
    require(len(initial)==32 and relative_arrivals(initial)==rec.noise,"different initial exploration")
    residual = advance(check,model,[],initial,"free")
    check.inspect(folder/"base.nvm",stats["initial"],model)
    view = audit.probes(rec.seed)
    base = marker_compare.load(folder/"B.json.gz",stats["trace"])
    baseline = scores.evaluate(check,model,residual,base,view,stats["baseline"],GROUPS)
    recorded = None
    if pair==audit.GUEST:
        recorded = archive(lab/"14"/name,stats["binary"])
        require(audit.schedule(*recorded)==rec.table and
                audit.stable(lab/"14"/name,*recorded,audit.ancestry(lab,name,recorded[0]))==texts,
                "wrong guest or screens")
        scores.compare_live(recorded,check,"base","free",initial,stats["initial"])
        scores.compare_live(recorded,check,"B","blind",base)
    arms,neural = {},{}
    spontaneous = None
    for arm in ARMS:
        b = stats["branches"][arm]
        data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        require(set(data)=={"history","blind","free","delayed"} and set(b["tests"])==set(TIMES)
                and len(data["history"])==24 and len(data["free"])==60,"incomplete branch")
        history = data["history"]
        if arm=="N":
            require(previous["history"][:12]==history[:12],"different unassisted first pass")
        noise = relative_arrivals((history+data["free"])[:60] if arm=="F" else data["free"])
        if spontaneous is None:
            spontaneous = noise
        require(noise==spontaneous,"unmatched free background")
        state = marker_compare.copy_state(model)
        carry = residual
        tests,graphs = {},{}
        for step,block,q,file,sha_key in (("0","history","blind",arm,"state"),
                                          ("60","free","delayed",arm+"-60","late")):
            phase = "free" if step=="60" or arm=="F" else "lesson"
            lag = 600 if arm=="L" and phase=="lesson" else 300
            carry = advance(check,state,carry,data[block],phase,lag)
            require(state.end==(56+int(step))*WINDOW,"incorrect branch duration")
            check.inspect(folder/(file+".nvm"),b[sha_key],state)
            if arm!="F":
                graphs[step] = state.edges.copy()
            tests[step] = scores.evaluate(check,state,carry,data[q],view,b["tests"][step],GROUPS)
            if step=="0":
                scores.compare_live(recorded,check,arm,phase,history,b[sha_key])
                scores.compare_live(recorded,check,arm,"blind",data[q])
        lesson = correction(arm,history,tests)
        require(lesson.get("examples",0)==b["examples"],"incorrect dose")
        if arm in ("D","H"):
            previous,old = data,graphs
        elif arm in ("L","N"):
            key = "LD" if arm=="L" else "HN"
            neural[key] = {k:neural_pair(previous[k],data[k]) for k in data}
            for step in TIMES:
                neural[key]["edges_"+step] = dict(
                    different_keys=len(old[step].keys() ^ graphs[step].keys()),
                    different_weights=sum(old[step][k]!=graphs[step][k]
                                          for k in old[step].keys() & graphs[step].keys()))
        arms[arm] = dict(lesson=lesson,tests=tests,activity=activity(history),choices=[r["sent"] for r in history],
                         examples=[r.get("example") for r in history])
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],source=journal.fingerprint(report),
                baseline=baseline,arms=arms,neural=neural,totals=check.totals)


def changes(before,after,items=GROUPS["fresh"]):
    """Count switched images once, whether the change helps, hurts or preserves an error."""
    out = dict(gains=0,losses=0,switches=0,gained_points=0,lost_points=0)
    for cue in items:
        correct = mixed_audit.expected(cue)
        old,new = before["replies"][cue],after["replies"][cue]
        if old!=new:
            out["switches"] += 1
            if new==correct:
                out["gains"] += 1
                out["gained_points"] += weight(cue)
            if old==correct:
                out["losses"] += 1
                out["lost_points"] += weight(cue)
    diff = out["gained_points"]-out["lost_points"]
    require(diff==count(after,items)["points"]-count(before,items)["points"],"inconsistent paired changes")
    return dict(**out,wins=int(diff>0),ties=int(diff==0),defeats=int(diff<0),net=diff)


def summary(cases):
    groups = {}
    for arm in ARMS:
        blocks = [c["arms"][arm] for c in cases]
        groups[arm] = dict(lesson=scores.total(b["lesson"] for b in blocks),
                           activity=scores.total(b["activity"] for b in blocks),
                           tests={t:scores.total(count(b["tests"][t]) for b in blocks) for t in TIMES},
                           delay=scores.total(changes(b["tests"]["0"],b["tests"]["60"]) for b in blocks))
    pairs = {a+b:{t:scores.total(changes(scores.result(c,b,t),scores.result(c,a,t)) for c in cases)
                  for t in TIMES} for a,b in PAIRS}
    neural = {key:{k:scores.total(c["neural"][key][k] for c in cases) for k in cases[0]["neural"][key]}
              for key in ("LD","HN")}
    return dict(networks=len(cases),neural=neural,baseline=scores.total(count(c["baseline"]) for c in cases),
                groups=groups,pairs=pairs)


def submit(pool,tasks,timeout,*,worker=None):
    """Read each branch tree only after its complete results.json was atomically published."""
    pending = dict(enumerate(tasks))
    deadline = time.monotonic()+timeout
    results = {}
    while pending:
        for i,task in list(pending.items()):
            if (task[1]/"results.json").is_file():
                results[i] = pool.submit(worker or verify,task)
                del pending[i]
        for future in results.values():
            if future.done():
                future.result()
        if pending:
            require(time.monotonic()<deadline,"missing completed configurations")
            time.sleep(3)
    return [results[i].result() for i in range(len(tasks))]


def compare(lab,dest,jobs,timeout=0):
    require(1<=jobs<=6,"invalid parallelism")
    tasks = []
    with TemporaryDirectory() as work:
        for name in mixed_score.NAMES:
            rec,texts = span_score.inputs(lab,name,Path(work)/name)
            require(not tasks or tasks[0][-1]==texts,"guest images differ")
            for n in reversed(WIDTHS):
                for w in (101,102,103):
                    tasks.append((lab,dest/name/f"n{n}-s{w}",name,(n,w),rec,texts))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = submit(pool,tasks,timeout)
    return dict(totals=scores.total(c["totals"] for c in cases),overall=summary(cases),
                by_size={n:summary([c for c in cases if c["hidden"]==n]) for n in WIDTHS},
                by_guest={s:summary([c for c in cases if c["seed"]==s]) for s in (7811,7813)},
                by_cell={f"{s}-{n}":summary([c for c in cases if c["seed"]==s and c["hidden"]==n])
                         for s in (7811,7813) for n in WIDTHS},cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    parser.add_argument("--wait",type=int,default=0,help="Seconds to wait for unfinished scale runs")
    args = parser.parse_args()
    os.umask(0o077)
    data = compare(args.lab.resolve(),args.dest.resolve(),args.jobs,args.wait)
    with args.out.open("x") as stream:
        print(journal.compact(data),file=stream)
    print(data["totals"])
