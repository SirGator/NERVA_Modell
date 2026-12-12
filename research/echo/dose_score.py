"""E8e. Measure recovery step by step and after an independent free interval at each dose."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .dose import BASES
from .dose_audit import schedule
from .lesson_score import Replay
from .spacing_audit import schedule as previous_schedule
from .spacing_score import trace
from .transfer_audit import archive


def score(lab,name,dest):
    dest.mkdir(parents=True)
    binary = lab/"echo-space"
    build = journal.fingerprint(binary)
    parent,folder = lab/"spacing"/name,lab/"dose"/name
    prior,first = archive(parent,build)
    meta,rows = archive(folder,build)
    schedule(meta,prior,rows)
    with TemporaryDirectory() as work:
        rec = Replay(lab/"echo",lab/"long"/name,Path(work))
        previous_schedule(prior,rec.meta,first,journal.fingerprint(parent/"wrong.nvm"))
        rec.binary = binary
        reference = [dict(sent=r["sent"],noise=r["noise"],net=r["net"]) for r in rec.rows
                     if r["arm"]=="D" and r["stage"]=="interval"]
        require(len(reference)==32,"missing reference interval")
        branches = {}
        for base in BASES:
            prefix = []
            initial = rec.path("wrong")
            for n in (12,24,36):
                key = f"{base}-{n}"
                source,settings,stream,arm = (parent,prior,first,base) if n==12 else (folder,meta,rows,key)
                batch = [r for r in stream if r["arm"]==arm]
                require(len(batch)==24 and len(prefix)==n-12,"missing demonstration block")
                result = trace(rec,source,settings,arm,batch,dest,reference,initial=initial,prefix=prefix)
                initial = folder/(key+".nvm")
                require(journal.fingerprint(initial)==meta["checkpoints"][key],"changed state link")
                prefix = result["states"]
                branches[key] = result
        data = dict(seed=rec.seed,branches=branches,before=rec.tests["wrong","before"],
                    journal=meta["hashes"]["journal.jsonl"],binary=build,parent=meta["parent_journal"])
        journal.store(dest/"results.json",data)
        return data


def comparison(results):
    require(sorted(r["seed"] for r in results)==[7811,7813],"missing guest")
    groups = {}
    for lag in (300,450):
        paths = [(r["branches"],first) for r in results for first in "xy"]
        branches = [p[f"{c}{lag}-36"] for p,c in paths]
        simultaneous = [j+1 for j in range(36) if all(b["states"][j]["scores"]["known"]==4
                                                      for b in branches)]
        summary = {}
        for n in (12,24,36):
            current = [p[f"{c}{lag}-{n}"] for p,c in paths]
            require(all(old["states"]==end["states"][:n] for old,end in zip(current,branches,strict=True)),
                    "noncumulative learning histories")
            summary[str(n)] = {group:dict(
                immediate=sum(b["immediate"]["scores"][group] for b in current),
                delayed=sum(b["delayed"]["scores"][group] for b in current),
                sustained=all(b["retained"][group] for b in current))
                for group in ("known","transfer","own")}
        groups[str(lag)] = dict(doses=summary,all_correct_at=simultaneous)
    return groups


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    args.dest.mkdir(parents=True)
    def run(name):
        return score(args.lab.resolve(),name,args.dest/name)
    with ThreadPoolExecutor(max_workers=2) as pool:
        report = comparison(list(pool.map(run,("7811-normal","7813-reverse"))))
    journal.store(args.dest/"comparison.json",report)
    print(journal.compact(report))
