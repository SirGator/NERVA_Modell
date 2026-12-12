"""H168. Exact counts over all local decay profiles up to the first free decision."""
import argparse
from itertools import product
from math import prod
import os
from pathlib import Path

from observatory import journal
from . import clause_replay, dendrite, tail_motor, terminal_audit as k
from .audit import require
from .long_audit import checked_lines

PROFILES = tuple(product((0,-1),repeat=3))  # Nonnegative = slow. Negative = fast.


def distribution(options):
    """Count assignments of per-port ranks. Different profiles can tie in rank."""
    require(options and all(options),"empty rank set")
    total = prod(map(len,options))
    quiet = prod(sum(r[0]==0 for r in ranks) for ranks in options)
    winners = [sum(prod(sum(t<r for t in other) for j,other in enumerate(options) if i!=j)
                   for r in ranks if r[0]) for i,ranks in enumerate(options)]
    ties = total-quiet-sum(winners)
    require(ties>=0,"overlapping winners")
    return dict(total=total,quiet=quiet,ties=ties,winners=winners)


def decide(ranks):
    best = max(ranks)
    return k.PORTS[ranks.index(best)] if best[0] and ranks.count(best)==1 else None


def replay(start,exe,seq):
    """For each port, enumerate its eight independent paths from the same origin."""
    observations = []
    for profile in PROFILES:
        state = start
        path = []
        for r,current in zip(seq,profile,strict=True):
            state,ticks,_ = dendrite.motor_window(state,exe,r,[current]*len(k.PORTS))
            path.append(ticks)
        observations.append(path)
    return observations


def check(seq,paths,cue):
    ports = range(len(k.PORTS))
    actual = [PROFILES.index(tuple(-int(r["net"]["dendritic"]["current"][p]<0) for r in seq))
              for p in ports]
    for j,r in enumerate(seq):
        bins = r["net"]["bins"]
        for t,measured in enumerate(bins):
            for field in ("motor","current","relay"):
                chosen = [paths[h][j][t][field][p] for p,h in enumerate(actual)]
                require(tail_motor.m.same_state(chosen,measured[field]),"profile column mismatch")
        options = []
        for p in ports:
            arrivals = sum(b["motor_arrivals"][p] for b in bins)
            scores = []
            for path in paths:
                spikes = [t for t,b in enumerate(path[j]) if b["motor"][p]]
                scores.append((len(spikes),-spikes[0] if spikes else 0,arrivals))
            options.append(scores)
        ranks = [options[p][h] for p,h in enumerate(actual)]
        observed = decide(ranks)
        require(r["net"]["keys"]==([observed] if observed else []),"profile decoder mismatch")
    port = k.PORTS.index(cue)
    def fixed(value):
        choices = list(options)
        choices[port] = [score for score,h in zip(options[port],PROFILES,strict=True) if h[1]==value]
        counts = distribution(choices)
        require(counts["total"]==2**86,"profile count")
        return counts
    slow,fast = fixed(0),fixed(-1)
    original = PROFILES[actual[port]]
    changed = list(ranks)
    changed[port] = options[port][PROFILES.index((original[0],-1-original[1],original[2]))]
    flipped = decide(changed)
    sufficient = slow["winners"][port]==2**86 and not sum(fast["winners"])
    return dict(trial=seq[0]["trial"],cue=cue,arm=seq[0]["arm"],task=seq[0]["task"],
                observed=observed,flipped=flipped,sufficient=sufficient,slow=slow,fast=fast,
                profiles=actual,ranks=options)


def measure(root):
    folder = root/"tests"
    study = clause_replay.lab.verify(root)
    meta,audit = (k.read(folder/f) for f in ("meta.json","audit.json"))
    require(meta["protocol"]==audit["protocol"]=="H166" and meta["completed"] and audit["replayed"]
            and meta["study"]==journal.fingerprint(root/"study.json")
            and audit["manifest_sha256"]==journal.fingerprint(folder/"meta.json"),"H166 archive")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    exe = tail_motor.verified(root.parent/"setup-H144")
    results,starts = [],{}
    for i,(run,case) in enumerate(zip(meta["runs"],clause_replay.schedule(),strict=True)):
        batch = rows[6*i:6*i+6]
        clause_replay.validate(case,i,6*i,run,batch)
        old = f"train/states/{case.arm}-0.nvm"
        require(old==run["old"] and study["artifacts"][old]==run["before"],"motor origin")
        if old not in starts:
            starts[old] = tail_motor.header(root/old,run["before"])
        seq = batch[:3]
        require(not any(r["executed"] for r in seq),"unexpected feedback")
        results.append(check(seq,replay(starts[old],exe,seq),case.cue))
    require(len(results)==96 and len(rows)==576,"coverage")
    print("sufficient",sum(r["sufficient"] for r in results))
    print("switches",sum(r["observed"]!=r["flipped"] for r in results))
    return dict(protocol="H168",recording=audit["manifest_sha256"],audit=journal.fingerprint(folder/"audit.json"),
                source=journal.fingerprint(Path(__file__)),motor=tail_motor.receipt(exe.parent),
                plan=journal.fingerprint(Path(__file__).with_name("H168.md")),ports=k.PORTS,results=results)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve recording")
    journal.store(args.output,measure(args.archive.resolve()))
