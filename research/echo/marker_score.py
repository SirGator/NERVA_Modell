"""E9c. Single-display substitutions at fixed history, followed by separate blind retention."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import field, marker, marker_audit, mixed_score
from .audit import require
from .lesson import process
from .spacing_score import relative_arrivals
from .transfer_audit import archive, restore

RUN = partial(process,field=(field.HIDDEN,field.WIRING))
SYMBOLS = ("blank","p","q")


def markers(rows,empty):
    result = {"blank":empty}
    for r in rows:
        key = r["feedback"]["text"] if r["feedback"] else "blank"
        require(key in SYMBOLS and result.setdefault(key,r["after"])==r["after"]
                and r["before"]==empty,"inconsistent marker image")
    require(len(set(result.values()))==3,"missing or indistinguishable marker images")
    return result


def compare(trials):
    """Split changes in correctness from changes of key. Never count silence as switching."""
    def n(condition):
        return sum(condition(r) for r in trials)
    def answer(r,key):
        return r["outcomes"][key]["sent"]
    def hit(r,key):
        return answer(r,key)==r["expected"]
    def changed(r,a,b):
        return r["outcomes"][a]["net"]["drive"]!=r["outcomes"][b]["net"]["drive"]
    output = dict(count=len(trials),examples=n(lambda r:r["example"] is not None),
                  correct=n(lambda r:hit(r,r["shown"])),
                  previous={k:n(lambda r:r["prior"]==k) for k in ("right","wrong","silent")},
                  drives=n(lambda r:changed(r,"p","q")),
                  keys=n(lambda r:answer(r,"p")!=answer(r,"q")),
                  reverts=n(lambda r:answer(r,r["shown"])!=answer(r,"blank")))
    output["by_image"] = {}
    for key in SYMBOLS:
        output["by_image"][key] = dict(
            correct=n(lambda r:hit(r,key)),silent=n(lambda r:answer(r,key) is None),
            repeats=n(lambda r:r["previous"] is not None and answer(r,key)==r["previous"]),
            switches=n(lambda r:r["previous"] is not None and answer(r,key) is not None
                       and answer(r,key)!=r["previous"]),
            changed=n(lambda r:answer(r,key)!=answer(r,"blank")))
    if trials and all(r["arm"] in ("P","Q") for r in trials):
        def advantage(r,key):
            return int(hit(r,r["shown"]))-int(hit(r,key))
        def inverse(r):
            return "q" if r["shown"]=="p" else "p"
        output["relative"] = {}
        for label,other in (("swapped",inverse),("absent",lambda r:"blank")):
            output["relative"][label] = dict(
                helps=n(lambda r:advantage(r,other(r))>0),harms=n(lambda r:advantage(r,other(r))<0))
    return output


def step(rec,source,target,row,image):
    # Input arguments contain paths to unannotated full screens only.
    with RUN(rec.binary,source,"lesson",target) as (decide,observe,_):
        sent,net = rec.step(decide,observe,[row["before"],image,row["stimulus"],row["demonstration"]])
    return dict(sent=sent,net=net)


def substitutions(rec,source,rows,images,work,final):
    trials = []
    for j,row in enumerate(rows):
        before = journal.fingerprint(source)
        actual = row["feedback"]["text"] if row["feedback"] else "blank"
        target = work/f"{j}.nvm"
        result = step(rec,source,target,row,images[actual])
        require(result==dict(sent=row["sent"],net=row["net"]),"split run differs from recording")
        if j%3:
            outcomes = {actual:result}
            for key in SYMBOLS:
                if key!=actual:
                    fork = work/f"{j}-{key}.nvm"
                    outcomes[key] = step(rec,source,fork,row,images[key])
                    fork.unlink()
            require(all(v["net"]["start"]==row["net"]["start"] for v in outcomes.values()),
                    "different clocks")
            previous = rows[j-1]["sent"]
            prior = "silent" if previous is None else "right" if previous==row["expected"] else "wrong"
            trials.append(dict(arm=row["arm"],i=row["i"],position=j%3+1,source=before,previous=previous,
                               prior=prior,expected=row["expected"],example=row["example"],shown=actual,
                               outcomes=outcomes))
        require(journal.fingerprint(source)==before,"changed original history")
        if j:
            source.unlink()
        source = target
    require(journal.fingerprint(source)==final,"split learning changed final state")
    return trials


def branch(rec,folder,meta,rows,images,dest,arm):
    lesson = [r for r in rows if r["arm"]==arm and r["phase"]=="lesson"]
    view = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
    state = folder/(arm+".nvm")
    digest = journal.fingerprint(state)
    require(digest==meta["checkpoints"][arm],"altered branch checkpoint")
    with TemporaryDirectory() as work:
        trials = substitutions(rec,folder/"x0.nvm",lesson,images,Path(work),digest)
    first,blind = mixed_score.probe(rec,state,view,verify=True,run=RUN)
    tests,records,noise = {"0":first},[dict(step=0,blind=blind)],[]
    last = 0
    for end in mixed_score.INTERVALS:
        target = dest/f"{arm}-{end}.nvm"
        actions = mixed_score.free(rec,state,target,end-last,run=RUN)
        noise.extend(relative_arrivals(actions))
        tests[str(end)],blind = mixed_score.probe(rec,target,view,run=RUN)
        records.append(dict(step=end,free=actions,blind=blind,sha256=journal.fingerprint(target)))
        state,last = target,end
    path = dest/(arm+".json.gz")
    journal.store(path,dict(trials=trials,retention=records))
    summaries = {str(p):compare([r for r in trials if r["position"]==p]) for p in (2,3)}
    stats = dict(tests=tests,positions=summaries,trace=journal.fingerprint(path),state=digest,
                 unaided=sum(r["sent"]==r["expected"] for r in lesson[::3]))
    return stats,noise,trials[0]["outcomes"]


def score(lab,name,dest):
    dest.mkdir(parents=True)
    with TemporaryDirectory() as temp:
        rec,_,_ = mixed_score.inputs(lab,name,Path(temp))
        rec.binary = lab/"09/echo-field"
        folder = lab/"09/marker"/name
        meta,rows = archive(folder,journal.fingerprint(rec.binary))
        require(marker_audit.schedule(meta,rows)==rec.table and rec.seed==meta["seed"],"wrong guest")
        old,_ = archive(lab/"09/field"/name,meta["binary"])
        require(meta["parent_journal"]==old["hashes"]["journal.jsonl"]
                and meta["checkpoints"]["x0"]==old["checkpoints"]["x0"]==journal.fingerprint(folder/"x0.nvm")
                and all(meta[k]==old[k]==rec.meta[k] for k in ("iso","blank","templates","layout","seed")),
                "different initial history")
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"]) for r in rows]
        rec.files.update(restore(folder,rows+extra,Path(temp)/"markers"))
        images = markers(rows,rec.templates[None])
        fn = partial(branch,rec,folder,meta,rows,images,dest)
        branches,baseline = {},None
        with ThreadPoolExecutor(max_workers=2) as pool:
            for arm,(stats,noise,first) in zip(marker.ARMS,pool.map(fn,marker.ARMS),strict=True):
                if baseline is not None:
                    require(baseline==(noise,first),"different free impulses or first feedback comparison")
                baseline = (noise,first)
                branches[arm] = stats
        result = dict(seed=rec.seed,binary=meta["binary"],journal=meta["hashes"]["journal.jsonl"],
                      branches=branches,images=images,initial=meta["checkpoints"]["x0"],
                      first={k:dict(sent=v["sent"],drive=v["net"]["drive"]) for k,v in first.items()})
        journal.store(dest/"results.json",result)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    args.dest.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda name:score(args.lab.resolve(),name,args.dest/name),mixed_score.NAMES))
