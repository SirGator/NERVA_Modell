"""E9d. Verify adaptive histories, isolated substitutions, guest controls and free continuations."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import delay_audit, delay_score, field_audit, marker_audit, marker_compare, mixed_audit
from .audit import require
from .lesson_audit import replay_turn
from .mixed_score import NAMES
from .transfer_audit import archive


def feedback(arm,j,previous):
    group,step = divmod(j,3)
    cue = marker_audit.CUES[group]
    target = mixed_audit.expected(cue)
    show = target if step==1 and previous!=target else None
    mark = marker_audit.marker(arm,group,step,previous==target)
    return dict(j=j,cue=cue,example=show,feedback=mark,expected=target)


def progress(history):
    """Report success after each kind of previous reply, including failures to act."""
    result = []
    for pos in range(3):
        part = history[pos::3]
        counts = dict(right=0,wrong=0,silent=0)
        hits = counts.copy()
        for row in part:
            if pos:
                prev = history[row["j"]-1]["sent"]
                prior = "silent" if prev is None else "right" if prev==row["expected"] else "wrong"
                counts[prior] += 1
                hits[prior] += row["sent"]==row["expected"]
        result.append(dict(correct=sum(r["sent"]==r["expected"] for r in part),
                           sent=[r["sent"] for r in part],prior=counts,successful=hits))
    return result


def compare_history(check,initial,work,arm,stats,trace,state,reference,physical):
    history,trials = trace["history"],trace["trials"]
    require(len(history)==24 and len(trials)==16,"unexpected teaching dose")
    source = initial
    controls,exposures = Counter(),[]
    base = 80*marker_audit.ARMS.index(arm)
    for j,item in enumerate(history):
        sent,net = item["sent"],item["net"]
        expected = feedback(arm,j,history[j-1]["sent"] if j else None)
        require(item==dict(expected,sent=sent,net=net),"inconsistent response to prior physical key")
        cue,example = item["cue"],item["example"] or ""
        symbol = item["feedback"]["text"] if item["feedback"] else ""
        row = dict(item,arm=arm,i=base+j,phase="lesson",port=net["choice"],before=check.texts[""],
                   after=check.texts[symbol],stimulus=check.texts[cue],demonstration=check.texts[cue+example])
        if physical:
            require(all(physical[base+j][k]==v for k,v in row.items()),"lesson differs from guest")
        if arm=="N":
            old = reference[base+j]["net"]
            shifted = [[t+check.lead-300,s] for t,s in old["spikes"]]
            controls["aligned"] += net==dict(old,spikes=shifted)
            controls["drives"] += net["drive"]==old["drive"]
            controls["keys"] += sent==reference[base+j]["sent"]
        if j%3:
            trial = trials[2*(j//3)+j%3-1]
            info = marker_compare.trial_info(row,history[j-1],journal.fingerprint(source))
            outcomes = trial["outcomes"]
            require(trial==dict(info,outcomes=outcomes) and set(outcomes)==set(marker_compare.IMAGES)
                    and outcomes[info["shown"]]==dict(sent=sent,net=net),"substitution has wrong prior state")
            for key,alternative in outcomes.items():
                if key!=info["shown"]:
                    check.packet(alternative,marker_compare.copy_state(state),"lesson",state.end+1,[],
                                 cue=cue,text="" if key=="blank" else key,example=example)
            check.totals.update(histories=1,variants=3)
        check.packet(item,state,"lesson",state.end+1,[],cue=cue,text=symbol,example=example)
        target = work/f"{base+j}.nvm"
        with delay_score.RUN(check.binary,source,"lesson",target,lead=check.lead) as (decide,observe,_):
            replay_turn(row,check.images,check.texts,check.table,decide,observe)
        if j:
            source.unlink()
        source = target
        exposures.append(row)
    require(journal.fingerprint(source)==stats["state"],"regenerated state mismatch")
    source.unlink()
    positions = {str(n):marker_compare.summary([t for t in trials if t["position"]==n]) for n in (2,3)}
    counts = progress(history)
    examples = [r for r in history if r["example"]]
    require(stats["positions"]==positions and stats["unaided"]==counts[0]["correct"]
            and stats["demonstrated"]==sum(r["sent"]==r["example"] for r in examples),
            "different pair counts")
    return dict(positions=positions,steps=counts,demonstrated=stats["demonstrated"],examples=len(examples),
                control=controls,volleys=delay_audit.volleys(exposures,check.lead))


def verify(lab,dest,name,lead,work):
    root = lab/"09"
    rec,texts,initial,_,meta = delay_score.inputs(lab,name,work/"inputs")
    _,reference = archive(root/"marker"/name,meta["binary"])
    _,prior = archive(root/"field"/name,meta["binary"])
    folder = dest/name/str(lead)
    stats = json.loads((folder/"results.json").read_text())
    require(stats["reference"]==meta["hashes"]["journal.jsonl"] and stats["lead"]==lead
            and stats["binary"]==journal.fingerprint(rec.binary) and stats["seed"]==rec.seed
            and set(stats["branches"])==set(marker_audit.ARMS)
            and stats["initial"]==meta["checkpoints"]["x0"],"incorrect reference or build")
    observed,actual = None,None
    if lead==delay_audit.LIVE:
        observed,actual = archive(root/"delay"/name,stats["binary"])
        delay_audit.schedule(observed,actual)
        require(observed["reference_journal"]==stats["reference"] and observed["seed"]==rec.seed
                and observed["checkpoints"]["x0"]==stats["initial"],"incorrect physical reference")
    elif lead==300:
        observed,actual = meta,reference
    check = delay_audit.Numerical(rec.table,rec.binary,rec.files,texts,lead)
    state = field_audit.Plasticity()
    for r in prior[:68]:
        state.advance(r["net"])
    check.inspect(initial,stats["initial"],state)
    noise = marker_compare.background(root,name)
    first,arms = None,{}
    for arm in marker_audit.ARMS:
        b = stats["branches"][arm]
        trace = marker_compare.load(folder/(arm+".json.gz"),b["trace"])
        model = marker_compare.copy_state(state)
        result = compare_history(check,initial,work,arm,b,trace,model,reference,actual)
        outcomes = trace["trials"][0]["outcomes"]
        require(first is None or first==outcomes,"different states before first feedback")
        first = outcomes
        immediate = check.inspect(folder/(arm+".nvm"),b["state"],model)
        if observed:
            require(observed["checkpoints"][arm]==b["state"],"physical state differs")
            check.totals.update(matched=80)
        # For a simulated arm the first probe has no live counterpart. Its
        # order, pixels, spikes and motor values are still checked independently.
        probes = trace["retention"][0]["blind"]
        require([r["cue"] for r in probes]==mixed_audit.probes(rec.seed),"probe order changed")
        physical = [r for r in actual if r["arm"]==arm and r["phase"]=="blind"] if actual else probes
        graphs,tests = marker_compare.retention(check,folder,arm,model,trace["retention"],b["tests"],physical,noise)
        if lead==300:
            original = root/"marker/results"/name
            old = json.loads((original/"results.json").read_text())["branches"][arm]
            previous = marker_compare.load(original/(arm+".json.gz"),old["trace"])
            require(previous==dict(trials=trace["trials"],retention=trace["retention"]),"E9c follow-up mismatch")
        arms[arm] = dict(result,tests=tests,graphs={"0":immediate,**graphs},trace=b["trace"])
    return dict(seed=rec.seed,lead=lead,control=observed["hashes"]["journal.jsonl"] if observed else None,
                results=journal.fingerprint(folder/"results.json"),arms=arms,totals=check.totals)


def evaluate(task):
    with TemporaryDirectory() as work:
        return verify(*task,Path(work))


def compare(lab,dest,jobs):
    require(1<=jobs<=8,"unexpected parallelism")
    tasks = [(lab,dest,n,t) for t in delay_audit.LEADS for n in NAMES]
    guests,counts = {name:{} for name in NAMES},Counter()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for (_,_,name,lead),report in zip(tasks,pool.map(evaluate,tasks),strict=True):
            counts.update(report["totals"])
            guests[name][str(lead)] = report
            print(name,lead,report["totals"],flush=True)
    return dict(guests=guests,totals=counts)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--jobs",type=int,default=2)
    args = parser.parse_args()
    os.umask(0o077)
    result = compare(args.lab.resolve(),args.dest.resolve(),args.jobs)
    with args.out.open("x") as stream:
        print(journal.compact(result),file=stream)
    print(result["totals"])
