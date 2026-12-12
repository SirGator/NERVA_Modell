"""E10. Verify the common cause, every freely chosen trajectory and both paired controls."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import marker_compare, mixed_audit, mixed_score, revision_audit as audit
from . import revision_score, stop_audit, stop_birth
from .audit import require
from .spacing_score import relative_arrivals
from .transfer_audit import WINDOW, archive

STEPS = (16,64,256,512)
ARMS = ("V","C","Y")


def assess(answers):
    require(set(answers)==set(audit.probes(0)) and all(v in ("a","d",None) for v in answers.values()),
            "invalid response set")
    def score(images):
        return sum(answers[c]==mixed_audit.expected(c) for c in images)
    return dict(replies=answers,silent=sum(v is None for v in answers.values()),identity=score("ad"),
                trained=score(("x "," x","xx")),new=score(stop_audit.FRESH))


def errors(base,taught):
    return [k for k in "ad" if base[k]==k and taught[k] not in (k,None)]


def recovery(wrong,tests):
    hits = {step:[c for c in wrong if tests[str(step)]["replies"][c]==c] for step in STEPS}
    return dict(hits=hits,first={c:next((s for s in STEPS if c in hits[s]),None) for c in wrong},
                stable=[c for c in wrong if all(c in hits[s] for s in STEPS[1:])])


def check_delivery(arm,actions,visible):
    """Match current key effects or the preceding archived exposure in the same interval."""
    require(arm in ARMS and len(actions)==len(visible)>0,"unknown arm or different block size")
    for j,r in enumerate(actions):
        expected = r["sent"] if arm=="V" else None if arm=="C" else visible[j-1]["sent"]
        require(r["shown"]==expected,"incorrect action effect")
    if arm=="Y":
        require(Counter(r["shown"] for r in actions)==Counter(r["sent"] for r in visible),
                "different frequency of screens")


def verify_probe(check,state,rows,view,stats,carry):
    require([r["cue"] for r in rows]==view,"wrong blind sequence")
    for j,r in enumerate(rows):
        check.packet(r,state,"blind",state.end+1+j*WINDOW,carry if j==0 else [],r["sent"])
    result = assess({r["cue"]:r["sent"] for r in rows})
    require(result==stats,"wrong score or blind reply")
    return dict(own=[result["replies"][k] for k in "ad"],
                **{k:v for k,v in result.items() if k!="replies"})


def match_guest(records,check,recorded,sha,slot):
    """Compare every logical observation with its independent live counterpart."""
    meta,live = recorded
    key,phase = slot
    physical = [r for r in live if (r["arm"],r["phase"])==(key,phase)]
    require(len(physical)==len(records),"different live length")
    for r,g in zip(records,physical,strict=True):
        require(all(g[k]==v for k,v in r.items() if k!="shown"),"neural trace differs from guest")
        if phase=="free":
            require(g.get("observed",g["answer"])==check.texts[r["shown"] or ""],
                    "free exposure differs from guest")
    if sha:
        require(meta["checkpoints"]["W" if key=="wrong" else key]==sha,"different checkpoint in guest")
    check.totals["matched"] += len(physical)


def verify(task):
    lab,folder,name,pair,table,images,texts,background = task
    path = folder/"results.json"
    stats = json.loads(path.read_text())
    binary = lab/"09/echo-stop"
    model,initial,source = audit.history(lab,name,pair)
    seed = int(name[:4])
    require((stats["seed"],stats["hidden"],stats["wiring"])==(seed,*pair)
            and stats["binary"]==journal.fingerprint(binary) and stats["screens"]==texts
            and stats["source"]==source and stats["initial"]==initial and set(stats["branches"])==set(ARMS),
            "unmatched K state, binary or screen set")
    check = audit.Numerical(table,binary,images,texts,width=pair[0],wiring=pair[1])
    check.inspect(lab/"09/stop/scale"/name/stop_birth.label(*pair)/"K.nvm",initial,model)
    view = audit.probes(seed)
    trace = marker_compare.load(folder/"W.json.gz",stats["trace"])
    baseline = verify_probe(check,model,trace["baseline"],view,stats["baseline"],[])
    require(len(trace["history"])==36,"incomplete exposure")
    for j,r in enumerate(trace["history"]):
        require((r["cue"],r["example"])==audit.demonstration(seed,j),"incorrect demonstration")
        check.packet(r,model,"lesson",model.end+1,[],r["sent"])
    check.inspect(folder/"W.nvm",stats["state"],model)
    taught = verify_probe(check,model,trace["blind"],view,stats["wrong"],[])
    affected = errors(stats["baseline"]["replies"],stats["wrong"]["replies"])
    recorded = None
    if pair==audit.GUEST:
        recorded = archive(lab/"10"/name,stats["binary"])
        require(audit.schedule(*recorded)==table and recorded[0]["checkpoints"]["K"]==initial,
                "different starting point")
        match_guest(trace["baseline"],check,recorded,None,("B","blind"))
        match_guest(trace["history"],check,recorded,stats["state"],("wrong","lesson"))
        match_guest(trace["blind"],check,recorded,None,("W","blind"))
    groups = {}
    for arm in ARMS:
        b = stats["branches"][arm]
        data = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        require([r["step"] for r in data]==list(STEPS) and set(b["tests"])==set(map(str,STEPS)),
                "wrong probe times")
        if arm=="V":
            donor = data
        state = marker_compare.copy_state(model)
        carry,misses,different = [],[],[]
        offset = 0
        probes = {}
        for block,actual in zip(data,donor,strict=True):
            step = block["step"]
            actions = block["free"]
            require(len(actions)==step-offset and relative_arrivals(actions)==background[offset:step],
                    "unmatched spontaneous drive")
            check_delivery(arm,actions,actual["free"])
            for index,(r,v) in enumerate(zip(actions,actual["free"],strict=True),offset+1):
                carry = check.packet(r,state,"free",state.end+1,carry,r["shown"])
                if r["sent"]!=v["sent"]:
                    misses.append(index)
                if r["shown"]!=v["shown"]:
                    different.append(index)
            require(state.end==(136+step)*WINDOW,"wrong free time")
            check.inspect(folder/f"{arm}-{step}.nvm",block["sha256"],state)
            item = verify_probe(check,state,block["blind"],view,b["tests"][str(step)],carry)
            probes[step] = dict(item,different_actions=len(misses),different_images=len(different))
            if recorded and arm!="Y" and step<=64:
                key = arm+str(step)
                match_guest(actions,check,recorded,block["sha256"],(key,"free"))
                match_guest(block["blind"],check,recorded,None,(key,"blind"))
            offset = step
        groups[arm] = dict(probes=probes,changed_actions=misses,**recovery(affected,b["tests"]))
    return dict(seed=seed,hidden=pair[0],wiring=pair[1],pilot=pair==audit.GUEST,source=journal.fingerprint(path),
                baseline=baseline,taught=taught,affected=affected,groups=groups,totals=check.totals)


def paired(cases,arm,step,matched=False):
    """Do not count return of an unaffected letter as a revision."""
    cells = Counter()
    networks = 0
    for case in cases:
        other = case["groups"][arm]
        if matched and other["probes"][step]["different_actions"]:
            continue
        networks += 1
        for key in case["affected"]:
            v = key in case["groups"]["V"]["hits"][step]
            c = key in other["hits"][step]
            cells["both" if v and c else "visible_only" if v else "control_only" if c else "neither"] += 1
    return dict(networks=networks,eligible=sum(cells.values()),
                **{k:cells[k] for k in ("both","visible_only","control_only","neither")})


def summarize(cases):
    def group(arm):
        branches = [c["groups"][arm] for c in cases]
        def totals(s):
            probes = [b["probes"][s] for b in branches]
            return dict(revised=sum(len(b["hits"][s]) for b in branches),
                        **{k:sum(p[k] for p in probes) for k in
                           ("identity","new","trained","different_actions","different_images")})
        return dict(stable=sum(len(b["stable"]) for b in branches),
                    first={str(s):sum(list(b["first"].values()).count(s) for b in branches) for s in (*STEPS,None)},
                    at={s:totals(s) for s in STEPS})
    def test(name):
        return {k:sum(c[name][k] for c in cases) for k in ("identity","trained","new")}
    return dict(networks=len(cases),eligible=sum(len(c["affected"]) for c in cases),
                baseline=test("baseline"),taught=test("taught"),groups={a:group(a) for a in ARMS},
                pairs={a:{s:dict(all=paired(cases,a,s),matched=paired(cases,a,s,True)) for s in STEPS}
                       for a in ("C","Y")})


def compare(lab,dest,jobs):
    require(1<=jobs<=8,"invalid parallelism")
    tasks = []
    with TemporaryDirectory() as work:
        for name in mixed_score.NAMES:
            rec,texts,_ = revision_score.inputs(lab,name,Path(work)/name)
            ref = marker_compare.background(lab/"09",name)
            background = [n for s in (32,128,512) for n in ref[s]]
            require(len(background)==512,"missing noise reference")
            for pair in reversed(stop_birth.PAIRS):
                folder = dest/name/stop_birth.label(*pair)
                tasks.append((lab,folder,name,pair,rec.table,rec.files,texts,background))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(verify,tasks))
    return dict(totals=sum((c["totals"] for c in cases),Counter()),overall=summarize(cases),
                pilot=summarize([r for r in cases if r["pilot"]]),
                additional=summarize([r for r in cases if not r["pilot"]]),
                by_size={n:summarize([r for r in cases if r["hidden"]==n]) for n in (4096,16384,32768)},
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
