"""E9f. Verify fresh motor trajectories, frozen outcomes, free continuations and paired contrasts."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import delay_audit, marker_compare, mixed_audit, mixed_score, stop_audit, stop_birth, stop_score
from .audit import require
from .marker_compare import copy_state, load
from .spacing_score import relative_arrivals
from .transfer_audit import WINDOW, archive

STEPS = (0,32,128,512)
TRAINED = ("x ","xx"," x")
CONTRASTS = (("S","L"),("S","K"),("K","L"))


def counts(replies):
    """Independently assign each credited task to a disjoint test set."""
    require(set(replies)==set(stop_audit.probes(0)) and all(v in ("a","d",None) for v in replies.values()),
            "wrong test set or action")
    hits = Counter()
    for cue,value in replies.items():
        letters = cue.strip()
        if not letters:
            continue
        if letters in ("a","d"):
            group = "own"
        elif letters[0] in "xoimvu":
            group = "previous"
        else:
            group = "novel_" if letters[0] in "hjrt" else ""
            group += "single" if len(letters)==1 else "double" if letters[0]==letters[1] else "mixed"
        hits[group] += int(value==mixed_audit.expected(cue))
    old = sum(hits[k] for k in ("single","double","mixed"))
    new = sum(hits["novel_"+k] for k in ("single","double","mixed"))
    return dict(hits=dict(hits),new=new,old=old,complete=new==28,replies=replies,
                unscored=[replies[k] for k in (" ","  ")],silent=sum(v is None for v in replies.values()))


def probe(check,state,rows,view,stats,carry=()):
    require(len(rows)==84 and [r["cue"] for r in rows]==view,"incomplete or reordered probe")
    for j,r in enumerate(rows):
        check.packet(r,state,"blind",state.end+1+j*WINDOW,carry if j==0 else [],cue=r["cue"])
    replies = {r["cue"]:r["sent"] for r in rows}
    measured = counts(replies)
    require(measured==stats,"wrong score or response")
    trained = [c for c in TRAINED if replies[c]==mixed_audit.expected(c)]
    return dict(new=measured["new"],old=measured["old"],hits=measured["hits"],trained=trained)


def free(check,state,rows,background,carry=()):
    require(relative_arrivals(rows)==background,"unmatched spontaneous drive")
    for r in rows:
        carry = check.packet(r,state,"free",state.end+1,carry)
    return carry


def lesson(check,state,arm,rows,stats):
    plan = stop_audit.roles(arm,rows)
    passed = arm=="S" and stop_audit.mastered(plan,rows)
    require(stats["steps"]==len(rows) and stats["mastery"] is passed and
            stats["examples"]==sum(p["role"]=="example" for p in plan),"wrong stopping report")
    for item,r in zip(plan,rows,strict=True):
        require(all(item[k]==r[k] for k in ("j","cue","feedback","example","expected")),
                "invalid external lesson")
        text = r["feedback"]["text"] if r["feedback"] else ""
        check.packet(r,state,"lesson",state.end+1,[],cue=r["cue"],text=text,example=r["example"] or "")


def verify_branch(check,source,folder,arm,stats,trace,view,background):
    model = copy_state(source)
    rows = trace["history"]
    lesson(check,model,arm,rows,stats)
    graphs = {"0":check.inspect(folder/(arm+".nvm"),stats["state"],model)}
    tests = stats["tests"]
    require(set(tests)==set(map(str,STEPS)) and [b["step"] for b in trace["retention"]]==list(STEPS),
            "altered test intervals")
    scores = []
    aligned = trace["aligned"]
    # Recreate the shorter free fork independently of the longer retention path.
    missing = 48-len(rows)
    if missing:
        full = [r for b in trace["retention"][1:] for r in b["free"]]
        noise = [n for t in STEPS[1:] for n in background[t]]
        require(aligned and aligned["step"]==missing and aligned["free"]==full[:missing],
                "different free choices before the matched time")
        branch = copy_state(model)
        carry = free(check,branch,aligned["free"],noise[:missing])
        require(branch.end==(68+48)*WINDOW,"unmatched exposure time")
        graphs["aligned"] = check.inspect(folder/(arm+"-aligned.nvm"),aligned["sha256"],branch)
        control = probe(check,branch,aligned["blind"],view,stats["aligned"],carry)
    else:
        require(aligned is None and stats["aligned"]==tests["0"],"redundant matched-time trial")
    carry = []
    for block in trace["retention"]:
        step = block["step"]
        if step:
            actions = block["free"]
            carry = free(check,model,actions,background[step],carry)
            graphs[str(step)] = check.inspect(folder/f"{arm}-{step}.nvm",block["sha256"],model)
        else:
            require(set(block)=={"step","blind"},"experience before first probe")
        require(model.end==(68+len(rows)+step)*WINDOW,"incorrect retention clock")
        scores.append(probe(check,model,block["blind"],view,tests[str(step)],carry))
    return dict(steps=len(rows),examples=stats["examples"],mastery=stats["mastery"],graphs=graphs,
                tests=scores,aligned=control if missing else scores[0],
                retained=all(len(s["trained"])==3 for s in scores))


def shifts(before,after):
    """Track empirical choice transitions, including silence, on the new probes alone."""
    shifts = Counter()
    for cue in stop_audit.FRESH:
        a,b = (s["replies"][cue] or "-" for s in (before,after))
        if a!=b:
            shifts[a+b] += 1
    return shifts


def verify(task):
    lab,folder,name,pair,table,images,texts,proof,background = task
    path = folder/"results.json"
    stats = json.loads(path.read_text())
    root = lab/"09"
    binary = root/"echo-stop"
    check = delay_audit.Numerical(table,binary,images,texts,width=pair[0],wiring=pair[1])
    source,sha,state = stop_audit.history(lab,name,pair)
    seed = int(name[:4])
    view = stop_audit.probes(seed)
    require((stats["hidden"],stats["wiring"])==pair and stats["seed"]==seed and stats["lead"]==1200
            and stats["binary"]==journal.fingerprint(binary) and stats["initial"]==sha
            and stats["birth"]==journal.fingerprint(source.parent/"results.json")
            and all(stats[k]==v for k,v in proof.items()) and set(stats["branches"])==set(stop_audit.LIMIT),
            "unmatched test history")
    check.inspect(source,sha,state)
    base = probe(check,state,load(folder/"x0.json.gz",stats["baseline_trace"]),view,stats["baseline"])
    if pair==stop_birth.GUEST:
        meta,actual = archive(root/"stop"/name,stats["binary"])
        require(stop_audit.schedule(meta,actual)==table and sha==meta["checkpoints"]["x0"],"wrong guest")
    arms = {}
    histories = {}
    for arm in stop_audit.LIMIT:
        b = stats["branches"][arm]
        require(b["initial"]==sha and b["baseline"]==stats["baseline"],"unmatched original probe")
        trace = load(folder/(arm+".json.gz"),b["trace"])
        arms[arm] = verify_branch(check,state,folder,arm,b,trace,view,background)
        histories[arm] = trace["history"]
        if pair==stop_birth.GUEST:
            recorded = [r for r in actual if r["arm"]==arm]
            replay = histories[arm]+trace["retention"][0]["blind"]
            require(len(replay)==len(recorded) and b["state"]==meta["checkpoints"][arm] and
                    all(all(r[k]==g[k] for k in r) for r,g in zip(replay,recorded,strict=True)),
                    "replay differs from guest")
            check.totals.update(matched=len(recorded))
    require(histories["S"]==histories["L"][:len(histories["S"])],"divergent S and L histories")
    immediate = {arm:b["tests"]["0"] for arm,b in stats["branches"].items()}
    immediate["x0"] = stats["baseline"]
    changes = {a+"-"+b:shifts(immediate[a],immediate[b]) for a,b in (("x0","K"),("K","S"),("S","L"))}
    return dict(seed=seed,hidden=pair[0],wiring=pair[1],baseline=base,arms=arms,
                same_K=histories["K"]==histories["L"][:32],changes=changes,
                totals=check.totals,source=journal.fingerprint(path))


def contrast(pairs):
    diff = [left-right for left,right in pairs]
    return dict(better=sum(d>0 for d in diff),equal=diff.count(0),worse=sum(d<0 for d in diff),total=sum(diff))


def summarize(cases):
    def group(arm):
        branches = [c["arms"][arm] for c in cases]
        columns = list(zip(*(b["tests"] for b in branches),strict=True))
        return dict(n=len(branches),steps=sum(b["steps"] for b in branches),
                    examples=sum(b["examples"] for b in branches),early=sum(b["steps"]<48 for b in branches)
                    if arm=="S" else 0,mastery=sum(b["mastery"] for b in branches),
                    retained=sum(b["retained"] for b in branches),
                    trained=[sum(len(t["trained"])==3 for t in column) for column in columns],
                    new=[sum(t["new"] for t in column) for column in columns],
                    old=[sum(t["old"] for t in column) for column in columns],
                    aligned=sum(b["aligned"]["new"] for b in branches),
                    hits=dict(sum((Counter(t["hits"]) for t in columns[0]),Counter())))
    def compare(a,b):
        values = [(c["arms"][a],c["arms"][b]) for c in cases]
        def paired(metric):
            return contrast((metric(x),metric(y)) for x,y in values)
        return dict(new=paired(lambda r:r["tests"][0]["new"]),late=paired(lambda r:r["tests"][-1]["new"]),
                    old=paired(lambda r:r["tests"][0]["old"]),aligned=paired(lambda r:r["aligned"]["new"]))
    return dict(baseline=sum(r["baseline"]["new"] for r in cases),
                same_K=sum(r["same_K"] for r in cases),
                changes={k:sum((c["changes"][k] for c in cases),Counter()) for k in ("x0-K","K-S","S-L")},
                arms={a:group(a) for a in stop_audit.LIMIT},
                paired={a+"-"+b:compare(a,b) for a,b in CONTRASTS})


def compare(lab,dest,jobs):
    require(1<=jobs<=8,"invalid parallelism")
    tasks = []
    screens = None
    with TemporaryDirectory() as work:
        for name in mixed_score.NAMES:
            rec,texts,_,proof = stop_score.inputs(lab,name,Path(work)/name)
            require(screens is None or screens==proof["screens"],"different guest screens")
            screens = proof["screens"]
            background = marker_compare.background(lab/"09",name)
            for pair in reversed(stop_birth.PAIRS):
                folder = dest/name/stop_birth.label(*pair)
                tasks.append((lab,folder,name,pair,rec.table,rec.files,texts,proof,background))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(verify,tasks))
    return dict(totals=sum((c["totals"] for c in cases),Counter()),overall=summarize(cases),
                by_size={str(n):summarize([r for r in cases if r["hidden"]==n]) for n in (4096,16384,32768)},
                cases=cases)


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
