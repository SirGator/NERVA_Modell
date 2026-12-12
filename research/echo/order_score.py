"""E8c. Compare all recorded orders and follow every branch through the same free interval."""
import argparse
from itertools import combinations
import json
from math import fsum
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .lesson import TARGET, process
from .lesson_score import Replay, summarize
from .order import ARMS, demonstrations
from .transfer_audit import archive


def weights(binary, checkpoint):
    result = json.loads(subprocess.check_output([binary,"--inspect",checkpoint]))
    graph = {(i,p):w for i,p,w,plastic,_ in result["edges"] if plastic}
    require(len(graph)+2==len(result["edges"]),"duplicate or unexpected fixed projection")
    return graph


def difference(left,right):
    delta = [abs(left.get(e,0)-right.get(e,0)) for e in left.keys()|right.keys()]
    return dict(only_one=len(left.keys()^right.keys()),changed=sum(d>0 for d in delta),
                total=fsum(delta),maximum=max(delta,default=0))


def interval(rec, source, save):
    """Continue from the plastic state. Feedback is an archived effect of the new choice."""
    blank = rec.templates[None]
    with process(rec.binary,source,"free",save) as (decide,observe,_):
        actions = []
        for _ in range(32):
            proposal = decide(*([rec.files[blank]]*4))
            port = proposal["choice"]
            sent = rec.table[port] if port is not None else None
            net = observe(rec.files[rec.templates[sent]])
            require(port==net["choice"],"changed choice in free interval")
            actions.append(dict(sent=sent,noise=proposal["noise"],net=net))
    return actions


def score(parent,folder,dest,binary):
    meta,rows = archive(folder,journal.fingerprint(binary))
    require(meta["order"] and len(rows)==len(ARMS)*24, "incomplete comparison")
    dest.mkdir(parents=True)
    with TemporaryDirectory() as work:
        rec = Replay(binary,parent,Path(work))
        require(meta["parent_journal"]==rec.meta["hashes"]["journal.jsonl"]
                and rec.meta["mislead"]==12 and meta["seed"]==rec.seed
                and meta["layout"]==rec.meta["layout"] and meta["templates"]==rec.meta["templates"]
                and meta["blank"]==rec.templates[None] and
                meta["checkpoints"]["wrong"]==rec.meta["checkpoints"]["wrong"], "wrong parent")
        control = "x1" if rec.table=="ad" else "y1"
        reference = [dict(sent=r["sent"],noise=r["noise"],net=r["net"]) for r in rec.rows
                     if r["arm"]=="D" and r["stage"]=="interval"]
        require(len(reference)==32, "missing reference interval")
        branches,graphs = {},{}
        for j,arm in enumerate(ARMS):
            lesson = rows[24*j:24*j+12]
            probes = rows[24*j+12:24*j+24]
            require(all(r["arm"]==arm for r in lesson+probes)
                    and [r["cue"] for r in lesson]==demonstrations(arm)
                    and all(r["example"]==TARGET[r["cue"]] for r in lesson)
                    and [r["cue"] for r in probes]==rec.order and
                    [(r["before"],r["stimulus"]) for r in probes]==rec.pictures, "mismatched probes")
            source, save = folder/(arm+".nvm"), dest/(arm+"-late.nvm")
            require(journal.fingerprint(source)==meta["checkpoints"][arm],"altered branch")
            immediate = summarize(rec.order,[r["sent"] for r in probes])
            require(rec.probe(source)==immediate,"blind replay mismatch")
            free = interval(rec,source,save)
            require([r["noise"]["arrivals"] for r in free]==[r["noise"]["arrivals"] for r in reference],
                    "unmatched spontaneous drive")
            journal.store(dest/(arm+".json.gz"),free)
            delayed = rec.probe(save)
            graphs[arm] = weights(binary,source)
            if arm==control:
                require(free==reference and immediate==rec.tests["D","immediate"]
                        and delayed==rec.tests["D","delayed"]
                        and journal.fingerprint(source)==rec.meta["checkpoints"]["D"]
                        and journal.fingerprint(save)==rec.meta["checkpoints"]["D-late"], "D replay mismatch")
            branches[arm] = dict(immediate=immediate,delayed=delayed,teacher=[r["sent"] for r in lesson],
                                 plastic=len(graphs[arm]),late=journal.fingerprint(save),
                                 free=journal.fingerprint(dest/(arm+".json.gz")),
                                 retained=immediate["scores"]["known"]==delayed["scores"]["known"]==4)
        differences = {a+"-"+b:difference(graphs[a],graphs[b]) for a,b in combinations(ARMS,2)}
        result = dict(seed=rec.seed,control=control,branches=branches,differences=differences,
                      journal=meta["hashes"]["journal.jsonl"],binary=meta["binary"],
                      parent=meta["parent_journal"])
        journal.store(dest/"results.json",result)
        return result


def compare(results):
    require(sorted(r["seed"] for r in results)==[7811,7813],"need both starting states")
    return {str(n):{time:all(r["branches"][letter+str(n)][time]["scores"]["known"]==4
                        for r in results for letter in "xy") for time in ("immediate","delayed")}
            for n in (1,2,3,6)}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path,help="private E8 archive containing long, order and echo")
    parser.add_argument("dest",type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    results = [score(args.lab/"long"/name,args.lab/"order"/name,args.dest/name,args.lab/"echo")
               for name in ("7811-normal","7813-reverse")]
    summary = compare(results)
    journal.store(args.dest/"comparison.json",summary)
    print(summary)
