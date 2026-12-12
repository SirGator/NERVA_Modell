"""E8g. Exploratory offline probes after each counterexample or control demonstration."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .counter import ARMS
from .counter_audit import schedule
from .cursor_audit import schedule as cursor_schedule
from .cursor_score import observed, replay
from .lesson import process
from .lesson_score import Replay
from .order_score import interval
from .spacing_score import relative_arrivals
from .transfer_audit import archive, restore


def measure(lab,name,dest):
    dest.mkdir(parents=True)
    folder = lab/"counter"/name
    binary = lab/"echo-space"
    build = journal.fingerprint(binary)
    meta,rows = archive(folder,build)
    tests,earlier = archive(lab/"cursor"/name,build)
    schedule(meta,rows)
    cursor_schedule(tests,earlier)
    require(meta["probe_journal"]==tests["hashes"]["journal.jsonl"] and
            meta["parent_journal"]==tests["parent_journal"],"mismatched probes")
    branches = {}
    with TemporaryDirectory() as temp:
        work = Path(temp)
        rec = Replay(lab/"echo",lab/"long"/name,work)
        require(rec.meta["hashes"]["journal.jsonl"]==tests["base_journal"],"wrong calibration")
        rec.binary = binary
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        rec.files.update(restore(folder,rows+extra,work/"images"))
        reference = [r for r in rec.rows if r["arm"]=="D" and r["stage"]=="interval"]
        for arm in ARMS:
            base = arm[0]+"450-24"
            prior = [r for r in earlier if r["arm"]==base]
            batch = [r for r in rows if r["arm"]==arm]
            training,blind = batch[:24],batch[24:]
            source = folder/(base+".nvm")
            require(journal.fingerprint(source)==tests["checkpoints"][base]==meta["checkpoints"][base]
                    and [(r["cue"],r["stimulus"]) for r in blind]==[(r["cue"],r["stimulus"]) for r in prior],
                    "changed initial state or display")
            outcomes = [observed(prior)]
            records,delayed = [],[]
            for j,row in enumerate(training,1):
                target = work/f"{arm}-{j}.nvm"
                with process(binary,source,"lesson",target,lag=450) as (decide,observe,_):
                    fields = [row[k] for k in ("before","after","stimulus","demonstration")]
                    sent,net = rec.step(decide,observe,fields)
                    require(sent==row["sent"] and net==row["net"],"split learning trajectory")
                state,raw = replay(rec,target,blind,verify=j==24)
                outcomes.append(state)
                # This fork never feeds into the next demonstration.
                late = work/f"{arm}-{j}-late.nvm"
                free = interval(rec,target,late)
                require(relative_arrivals(free)==relative_arrivals(reference),"different background")
                later,late_rows = replay(rec,late,blind)
                delayed.append(later)
                records.append(dict(step=j,immediate=raw,free=free,delayed=late_rows,
                                    state=journal.fingerprint(target),late=journal.fingerprint(late)))
                source = target
            require(journal.fingerprint(source)==meta["checkpoints"][arm]==journal.fingerprint(folder/(arm+".nvm"))
                    and outcomes[-1]==observed(blind),"unmatched final state")
            trace = dest/(arm+".json.gz")
            journal.store(trace,records)
            branches[arm] = dict(outcomes=outcomes,after_free=delayed,trace=journal.fingerprint(trace))
    journal.store(dest/"results.json",dict(seed=meta["seed"],binary=build,branches=branches,
                                           journal=meta["hashes"]["journal.jsonl"]))
    return name


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    args.dest.mkdir(parents=True)
    def run(name):
        return measure(args.lab.resolve(),name,args.dest/name)
    with ThreadPoolExecutor(max_workers=2) as pool:
        print(list(pool.map(run,("7811-normal","7813-reverse"))))
