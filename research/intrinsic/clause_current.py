"""H167. Decompose the local rate choice in a sealed H166 recording."""
import argparse
from functools import lru_cache
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import clause_audit, clause_replay, ordered_fields, terminal_audit as k
from .audit import require
from .letter_optics import sensor
from .long_audit import checked_lines
from .order_replay import memory


def interaction(values):
    a,b,c,d = values
    return (a-b)+(c-d)


def threshold(values):
    """Slow at or above the boundary. All-high and all-low are allowed."""
    a,b,c,d = (int(x) for x in values)
    s,v,i = a+b-c-d,a-b-c+d,interaction((a,b,c,d))
    gap = min(a,c)-max(b,d)
    require(2*gap == i-max(abs(s),abs(v)), "current identity")
    def score(r):
        return sum((a>=r,b<r,c>=r,d<r))
    best = max(map(score,(a,b,c,d,max(a,b,c,d)+1)))
    require((gap>0)==(best==4),"threshold feasibility")
    return dict(s=s,v=v,i=i,gap=gap,at_zero=score(0),upper_count=best)


def blocks(values):
    return np.asarray(values).reshape(2,len(ordered_fields.DISTANCES),256)


def contributions(x,coeff,n):
    delta = interaction(x)
    terms = n*coeff*delta
    return dict(totals=blocks(terms).sum(axis=2).tolist(),
                active=int(np.count_nonzero(terms)),absolute=int(np.abs(terms).sum()))


def optical(images,raw,x):
    diff = (interaction(np.asarray(images,dtype=np.int16))!=0).any(2)
    a,b = interaction(raw)!=0,interaction(x)!=0
    return dict(pixels=int(diff.sum()),outside=int(diff.sum()-diff[80:135].sum()),
                raw=blocks(a).sum(2).tolist(),encoded=blocks(b).sum(2).tolist(),
                gained=int(np.count_nonzero(b & ~a)),lost=int(np.count_nonzero(a & ~b)))


def measure(root):
    folder = root/"tests"
    study = clause_replay.lab.verify(root)
    meta,report = (k.read(folder/f) for f in ("meta.json","audit.json"))
    require(meta["protocol"]==report["protocol"]=="H166" and meta["completed"]
            and meta["study"]==journal.fingerprint(root/"study.json") and report["replayed"]
            and report["manifest_sha256"]==journal.fingerprint(folder/"meta.json"),"H166 archive")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    @lru_cache(maxsize=24)
    def frame(image,digest):
        rgb = sensor(folder,dict(image=image,sensor=digest))
        raw = ordered_fields.counts(rgb.sum(2,dtype=np.int16))
        require(raw.sum()==15776640,"pair coverage")
        return rgb,raw,ordered_fields.encode(raw)

    models,contacts,observations,trials = {},{},[],{}
    cases = clause_replay.schedule()
    for i,(run,case) in enumerate(zip(meta["runs"],cases,strict=True)):
        start = i*6
        arm,cue = case.arm,case.cue
        seq = rows[start:start+6]
        clause_replay.validate(case,i,start,run,seq)
        path = f"train/states/{arm}-0.nvm"
        require(run["old"]==path and run["before"]==study["artifacts"][path],"origin")
        if arm not in models:
            d = memory(root/path)
            require(d.n==96,"learning history")
            coeff = d.n*d.sxz-np.outer(d.sz,d.sx)
            models[arm] = d,coeff
            contacts[arm] = int(np.count_nonzero(coeff))
        d,coeff = models[arm]
        key = seq[0]["image"],seq[0]["sensor"]
        x = frame(*key)[2]
        terms = coeff*(d.n*x-d.sx)
        observed = seq[1]["net"]["dendritic"]["current"]
        require(terms.sum(axis=1).tolist()==observed,"local current")
        observations.append(dict(trial=i,arm=arm,task=case.task,cue=cue,
                                 active=int(np.count_nonzero(terms)),value=observed[k.PORTS.index(cue)]))
        trials[arm,cue,case.task] = i,key

    results = []
    for group in report["quartets"]:
        arm,cue = group["arm"],group["cue"]
        ids,keys = zip(*(trials[arm,cue,t] for t in clause_audit.NEW))
        require(list(ids)==group["trials"],"quartet order")
        images,raw,x = (np.stack(t) for t in zip(*(frame(*key) for key in keys)))
        d,coeff = models[arm]
        local = contributions(x,coeff[k.PORTS.index(cue)],d.n)
        a,b,c,e = values = [observations[t]["value"] for t in ids]
        normal,reverse = threshold(values),threshold((b,a,e,c))
        require(sum(map(sum,local["totals"]))==normal["i"]==-reverse["i"],"interaction decomposition")
        rates = "".join("L" if v>=0 else "F" for v in values)
        print(arm,cue,values,rates,group["responses"],normal,reverse["upper_count"])
        results.append(dict(arm=arm,cue=cue,trials=ids,values=values,rates=rates,responses=group["responses"],
                            normal=normal,reverse=reverse,local=local,visual=optical(images,raw,x)))
    require(len(rows)==576 and len(trials)==96 and len(results)==12 and
            len({(g["arm"],g["cue"]) for g in results})==12,"coverage")
    return dict(protocol="H167",recording=report["manifest_sha256"],audit=journal.fingerprint(folder/"audit.json"),
                plan=journal.fingerprint(Path(__file__).with_name("H167.md")),source=journal.fingerprint(Path(__file__)),
                contacts=contacts,observations=observations,distances=ordered_fields.DISTANCES,results=results)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve recording")
    journal.store(args.output,measure(args.archive.resolve()))
