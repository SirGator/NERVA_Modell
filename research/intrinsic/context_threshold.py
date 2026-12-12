"""H164. Offline feasibility of a single signed-current boundary for each local cell."""
import argparse
from itertools import combinations
import os
from pathlib import Path

from observatory import journal
from .audit import require
from .dendrite import ARMS
from .long_audit import checked_lines
from .terminal_audit import read, PORTS

TASKS = (20,22,24,26,28,30,32)


def limits(pairs):
    """Integer intervals (q,p]. Only report counts and witnesses of incompatibility."""
    require(bool(pairs),"no observations")
    lower = max(q for p,q in pairs.values())
    upper = min(p for p,q in pairs.values())
    usable = {i:(p,q) for i,(p,q) in pairs.items() if q<p}
    conflicts = [[a,b] for a,b in combinations(usable,2)
                 if max(usable[a][1],usable[b][1])>=min(usable[a][0],usable[b][0])]
    # Any nonempty intersecting subfamily includes its least upper endpoint.
    best = max(sum(q<r<=p for p,q in pairs.values()) for r,_ in pairs.values())
    require((lower<upper)==(best==len(pairs)) and
            (not conflicts)==(best==len(usable)),"inconsistent interval arithmetic")
    return dict(pairs=pairs,lower_exclusive=lower,upper=upper,feasible=lower<upper,
                individual=len(usable),at_zero=sum(q<0<=p for p,q in pairs.values()),
                upper_count=best,conflicts=conflicts)


def currents(root):
    folder = root/"tests"
    meta,report = (read(folder/f) for f in ("meta.json","audit.json"))
    digest = journal.fingerprint(folder/"meta.json")
    require(meta["protocol"]==report["protocol"]==root.name and meta["completed"]
            and meta["study"]==journal.fingerprint(root/"study.json")
            and report["replayed"] and report["manifest_sha256"]==digest,"recording")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    data = {}
    for run in meta["runs"]:
        i = run["first"]
        start = rows[i]
        preview,visible = start.get("preview",1),start.get("visible",1)
        arm,task,cue = start["arm"],start["task"],start["cue"][0]
        r = rows[i+preview]
        label = (arm,task,cue,preview,visible)
        require(label not in data and run["count"]==preview+visible+4 and
                rows[i+preview-1]["external"]==[cue] and r["trial"]==start["trial"]
                and r["slot"]==preview and r["role"]=="observe","cue onset")
        data[label] = r["net"]["dendritic"]["current"][PORTS.index(cue)]
    return dict(manifest=digest,training=meta["lessons"],program=read(root/"study.json")["artifacts"]["hold"]),data


def measure(directory):
    a,old = currents(directory/"H159")
    b,new = currents(directory/"H161")
    require(len(old)==60 and len(new)==108 and a["training"]==b["training"]
            and a["program"]==b["program"],"experiment identity")
    results,repeat = [],[]
    for arm in ARMS:
        for cue in "wx":
            v = {}
            for task in range(20,34):
                v[task] = (old if task<30 else new)[arm,task,cue,1,1]
                for preview,visible in ((1,1),(2,1),(1,2)):
                    if task in (20,21,30,31,32,33) and (task<30 or preview+visible>2):
                        observed = new[arm,task,cue,preview,visible]
                        repeat.append(dict(arm=arm,task=task,cue=cue,preview=preview,visible=visible,
                                           original=v[task],observed=observed))
            for reverse in ((False,True) if arm=="mixed" else (arm=="crossed",)):
                cases = {i:(v[i+int(reverse)],v[i+1-int(reverse)]) for i in TASKS}
                result = limits(cases)
                print(arm,cue,reverse,result["individual"],result["at_zero"],result["upper_count"],
                      result["lower_exclusive"],result["upper"],result["conflicts"])
                results.append(dict(arm=arm,cue=cue,reverse=reverse,**result))
    require(len(repeat)==84,"repeat coverage")
    print("Different repetitions",sum(r["observed"]!=r["original"] for r in repeat))
    return dict(protocol="H164",H159=a,H161=b,plan=journal.fingerprint(Path(__file__).with_name("H164.md")),
                source=journal.fingerprint(Path(__file__)),results=results,repeat=repeat)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not any(args.output.resolve().is_relative_to(
            (args.directory/name).resolve()) for name in ("H159","H161")),"preserve recordings")
    journal.store(args.output,measure(args.directory.resolve()))
