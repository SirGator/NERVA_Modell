"""E8d. Blind recovery curves and retention after 32 matched spontaneous decisions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .lesson import TARGET, process
from .lesson_score import Replay, changes, curve, summarize
from .order_score import interval
from .spacing import ARMS, LAGS
from .spacing_audit import schedule
from .transfer_audit import archive


def relative_arrivals(interval):
    return [[(t-r["net"]["start"],p) for t,p in r["noise"]["arrivals"]] for r in interval]


def trace(rec,folder,meta,arm,rows,dest,reference,*,initial=None,prefix=()):
    """Fork a frozen blind probe after every example. Never resume from a probe."""
    training,tests = rows[:12],rows[12:]
    source = initial if initial is not None else rec.path("wrong")
    states = list(prefix)
    for r in training:
        target = rec.work/f"{arm}-{r['j']}.nvm"
        with process(rec.binary,source,"lesson",target,lag=meta["lags"][arm]) as (decide,observe,_):
            fields = [r[k] for k in ("before","after","stimulus","demonstration")]
            choice,net = rec.step(decide,observe,fields)
            require(choice==r["sent"] and net==r["net"],"split replay mismatch")
        states.append(rec.probe(target))
        source = target
    actual = folder/(arm+".nvm")
    require(journal.fingerprint(source)==meta["checkpoints"][arm]==journal.fingerprint(actual),
            "split checkpoint mismatch")
    immediate = summarize(rec.order,[r["sent"] for r in tests])
    require(states[-1]==immediate and [(r["before"],r["stimulus"]) for r in tests]==rec.pictures,
            "wrong immediate blind result")
    save = dest/(arm+"-late.nvm")
    free = interval(rec,actual,save)
    require(relative_arrivals(free)==relative_arrivals(reference),
            "different free background")
    journal.store(dest/(arm+".json.gz"),free)
    delayed = rec.probe(save)
    if arm==("x300" if rec.table=="ad" else "y300"):
        require(free==reference and delayed==rec.tests["D","delayed"]
                and journal.fingerprint(save)==rec.meta["checkpoints"]["D-late"],"D retention mismatch")
    before = rec.tests["wrong","before"]
    return dict(immediate=immediate,delayed=delayed,teacher=[r["sent"] for r in training],
                matching=sum(r["sent"]==TARGET[r["cue"]] for r in training),
                states=states,curve=curve(before,states),plastic=sum(training[-1]["net"]["edges"]),
                late=journal.fingerprint(save),free=journal.fingerprint(dest/(arm+".json.gz")),
                **changes(rec.tests["base","before"],before,immediate,delayed))


def score(lab,name,dest):
    dest.mkdir(parents=True)
    folder = lab/"spacing"/name
    binary = lab/"echo-space"
    meta,rows = archive(folder,journal.fingerprint(binary))
    with TemporaryDirectory() as work:
        rec = Replay(lab/"echo",lab/"long"/name,Path(work))
        schedule(meta,rec.meta,rows,journal.fingerprint(folder/"wrong.nvm"))
        rec.binary = binary
        reference = [dict(sent=r["sent"],noise=r["noise"],net=r["net"]) for r in rec.rows
                     if r["arm"]=="D" and r["stage"]=="interval"]
        require(len(reference)==32,"missing reference interval")
        branches = {}
        for j,arm in enumerate(ARMS):
            branches[arm] = trace(rec,folder,meta,arm,rows[j*24:j*24+24],dest,reference)
        result = dict(seed=rec.seed,branches=branches,before=rec.tests["wrong","before"],
                      journal=meta["hashes"]["journal.jsonl"],binary=meta["binary"],
                      parent=meta["parent_journal"])
        journal.store(dest/"results.json",result)
        return result


def compare(results):
    require(sorted(r["seed"] for r in results)==[7811,7813],"need both starting states")
    comparison = {}
    for lag in LAGS:
        branches = [r["branches"][f"{first}{lag}"] for r in results for first in "xy"]
        comparison[str(lag)] = {group:dict(
            immediate=all(b["immediate"]["scores"][group]==4 for b in branches),
            delayed=all(b["delayed"]["scores"][group]==4 for b in branches),
            sustained=all(b["retained"][group] for b in branches))
            for group in ("known","transfer","own")}
    return comparison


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
        comparison = compare(list(pool.map(run,("7811-normal","7813-reverse"))))
    journal.store(args.dest/"comparison.json",comparison)
    print(journal.compact(comparison))
