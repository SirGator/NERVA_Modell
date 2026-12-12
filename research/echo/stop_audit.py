"""E9f. Infer the first eligible stop from visible responses, then verify every guest packet."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from observatory import journal
from . import delay_audit as delay
from . import field_audit, marker_audit, marker_compare, mixed_audit, repeat, repeat_audit, stop_birth
from .audit import require
from .repeat_audit import device
from .transfer_audit import archive, camera, restore

LIMIT = {"S":48,"K":32,"L":48}
GLYPHS = "hjrt"
FRESH = ([s for c in GLYPHS for s in (c,c+" "," "+c,c+c)]
         +[a+b for a in GLYPHS for b in GLYPHS if a!=b])


def probes(seed):
    def forms(alphabet):
        return [s for c in alphabet for s in (c,c+" "," "+c,c+c)]
    earlier = forms("xoimvu")+[" ","  "]+forms("bekw")+list(mixed_audit.MIXED)+["a","d"]
    return random.Random(seed).sample(earlier+FRESH,84)


def first_complete(plan,rows):
    """Count only a suffix of consecutive successful initial attempts, in visible order."""
    seen = set()
    for step,r in zip(plan,rows,strict=True):
        if step["role"]=="first":
            if r["sent"]==step["expected"]:
                seen.add(step["cue"])
            else:
                seen.clear()
            if len(seen)==3:
                return step["j"]+1
    return None


def mastered(plan,rows):
    return first_complete(plan,rows)==len(rows)


def roles(arm,rows):
    require(arm in LIMIT and (arm=="S" or len(rows)==LIMIT[arm]),"wrong condition or budget")
    plan = repeat_audit.plan_prefix("P",rows,LIMIT[arm])
    if arm=="S":
        require(len(rows)==(first_complete(plan,rows) or LIMIT[arm]),"incorrect stopping time")
    return plan


def schedule(meta,rows):
    require(all(meta.get(k) is True for k in ("stop","repeat","delay","marker","field","lesson"))
            and meta["spacing"] is False and "lags" not in meta and meta["source"]=="environment"
            and meta.get("model") is None and meta.get("digest") is None and meta["lead"]==1200
            and (meta["hidden"],meta["wiring"])==(32768,101)
            and (meta["seed"],meta["layout"]) in ((7811,"normal"),(7813,"reverse")),
            "unexpected E9f configuration")
    n = len(rows)-3*84-32-48
    require(meta["rows"]==len(rows) and 3<=n<=48,"incomplete E9f recording")
    lengths = dict(LIMIT,S=n)
    return repeat_audit.verify_blocks(meta,rows,lengths,roles,probes)


def history(lab,name,pair):
    source,sha = stop_birth.verified(lab,name,pair)
    data = json.loads((source.parent/"results.json").read_text())
    state = field_audit.Plasticity()
    for key,count in (("base",32),("wrong",12),("x0",24)):
        records = marker_compare.load(source.parent/(key+"-learn.json.gz"),data["branches"][key]["trace"])
        require(len(records)==count,"incomplete birth history")
        for r in records:
            state.advance(r["net"])
    return source,sha,state


def ancestry(root,name,folder,meta):
    parent = root/"delay"/name
    old,rows = archive(parent,journal.fingerprint(root/"echo-delay"))
    delay.schedule(old,rows)
    source,sha,state = history(root.parent,name,(32768,101))
    require(all(meta[k]==old[k] for k in ("iso","seed","layout","blank","templates","parent_journal","lead"))
            and meta["reference_journal"]==old["hashes"]["journal.jsonl"]
            and meta["birth"]==journal.fingerprint(source.parent/"results.json")
            and meta["checkpoints"]["x0"]==sha==journal.fingerprint(folder/"x0.nvm"),
            "wrong guest or birth history")
    return state,repeat.references(root.parent,meta)


def stable(folder,meta,rows,texts):
    path = folder/"stable.jsonl"
    samples = list(map(json.loads,path.read_text().splitlines()))
    require(journal.fingerprint(path)==meta["hashes"]["stable.jsonl"] and len(samples)==28,
            "changed or incomplete display log")
    novel = [r for r in rows if r["arm"]=="S" and r["cue"] in FRESH]
    require(len(novel)==28 and {r["cue"] for r in novel}==set(FRESH),"wrong fresh probes")
    for item,r in zip(samples,novel,strict=True):
        cue = item["cue"]
        require(cue==r["cue"] and len(item["samples"])==3 and r["phase"]=="blind"
                and r["stimulus"] not in texts.values(),"ambiguous fresh probe")
        last = r["t"]
        for at,key in item["samples"]:
            require(last<at<=r["shown"] and key==r["stimulus"],"unstable display or timestamp")
            last = at
        require(last==r["shown"],"wrong selected image")
        texts[cue] = r["stimulus"]


def audit(lab,name):
    root = lab/"09"
    binary,folder = root/"echo-stop",root/"stop"/name
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = schedule(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = device(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    state,texts = ancestry(root,name,folder,meta)
    stable(folder,meta,rows,texts)
    practice = {a:[r for r in rows if r["arm"]==a and r["phase"]=="lesson"] for a in LIMIT}
    plan = {a:roles(a,b) for a,b in practice.items()}
    for j,r in enumerate(practice["S"]):
        require(all(r[k]==practice["L"][j][k] for k in ("before","after","stimulus","demonstration",
                    "answer","sent","net")),"S and L diverged before the stopping point")
    with TemporaryDirectory() as temp:
        work = Path(temp)
        rejected = repeat_audit.rejected_frames(folder,work,meta,rows,texts)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        check = delay.Numerical(table,binary,images,texts,width=32768,wiring=101)
        visual = repeat_audit.pixels(check,rows,probes)
        templates = images.copy()
        for symbol in "pq":
            key = texts[symbol]
            if key not in templates:
                templates[key] = work/(symbol+".ppm")
                journal.restore_frame(root/"delay"/name,key,templates[key])
        clock["markers"] = marker_audit.marker_video(folder,actions["marker_windows"],templates,
                                                      dict(visual,displays=texts),clock["frames"])
        graphs = repeat_audit.replay(check,folder,work,meta,rows,state,LIMIT)
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],birth=meta["birth"],
                journal=meta["hashes"]["journal.jsonl"],stable=meta["hashes"]["stable.jsonl"],
                units=meta["units"],hidden=meta["hidden"],wiring=meta["wiring"],lead=meta["lead"],
                checkpoints=graphs,device=actions,camera=clock,pixels=visual,rejected_frames=rejected,
                markers={a:Counter(r["feedback"]["text"] for r in b if r["feedback"]) for a,b in practice.items()},
                demonstrations=Counter(r["arm"] for r in rows if r["example"]),
                roles=plan,mastery=mastered(plan["S"],practice["S"]),motor=check.totals,
                replay=Counter(r["phase"] for r in rows))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=marker_compare.NAMES)
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
