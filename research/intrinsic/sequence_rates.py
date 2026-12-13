"""H194. Which first keys remain possible under arbitrary local decay choices?"""
import argparse
import os
from pathlib import Path

from observatory import journal
from . import rate_profiles as rates, sequence_study as lab, tail_motor, terminal_audit as k
from .audit import require
from .long_audit import checked_lines

PORTS = k.PORTS


def extend(start, exe, row):
    """Reuse each binary prefix for both extensions. No chosen key is fed back."""
    for profile in ("slow","fast"):
        state = tail_motor.simulate(start,exe,[row],profile)[0]
        ticks, = state.pop("windows")
        yield state,ticks


def rank(ticks, p, count):
    spikes = [t for t,b in enumerate(ticks) if b["motor"][p]]
    return len(spikes), -spikes[0] if spikes else 0, count


def explore(start, exe, rows):
    """All prefixes are shared until the first opportunity to act."""
    require(1 <= len(rows) <= 5 and not any(r["executed"] for r in rows) and
            not any(r["sent"] for r in rows[:-1]), "open loop only")
    actual = [0]*len(PORTS)
    states = [start]
    for j,r in enumerate(rows):
        net = r["net"]
        bins = net["bins"]
        paths = [out for s in states for out in extend(s,exe,r)]
        states,ticks = zip(*paths)
        actual = [2*h+int(v<0) for h,v in zip(actual,net["dendritic"]["current"],strict=True)]
        require(len(paths)==2**(j+1) and len(bins)==32,"paths")
        for t,b in enumerate(bins):
            for field in ("relay","motor","current"):
                chosen = [ticks[h][t][field][p] for p,h in enumerate(actual)]
                require(tail_motor.m.same_state(chosen,b[field]),"measured motor column")
        options = []
        for p in range(len(PORTS)):
            count = sum(b["motor_arrivals"][p] for b in bins)
            options.append([rank(path,p,count) for path in ticks])
        observed = rates.decide([opts[h] for opts,h in zip(options,actual,strict=True)])
        require(net["keys"]==([observed] if observed else []),"decoded key")
    distribution = rates.distribution(options)
    require(distribution["total"] == 2**(len(rows)*len(PORTS)), "profile space")
    return dict(observed=observed, profiles=actual, ranks=options, all=distribution,
                possible=[p for p,v in zip(PORTS,distribution["winners"],strict=True) if v],
                quiet=bool(distribution["quiet"]),tie=bool(distribution["ties"]),
                fired=[r["net"]["local"]["fired"] for r in rows],
                relay=bins[0]["relay"])


def shared(options):
    """Use one decay history for all ports, for comparison with independent rates."""
    return [rates.decide(list(column)) for column in zip(*options,strict=True)]


def singly(options,actual):
    """Count attainable first keys when only one port can change its entire history."""
    ranks = [col[h] for col,h in zip(options,actual,strict=True)]
    return [[rates.decide(ranks[:i]+[choice]+ranks[i+1:]) for choice in col]
            for i,col in enumerate(options)]


def measure(root):
    folder = root/"tests"
    study = lab.verify(root)
    meta,audit = (k.read(folder/f) for f in ("meta.json","audit.json"))
    require(meta["protocol"]==audit["protocol"]=="H192" and meta["completed"] and audit["replayed"]
            and meta["study"]==journal.fingerprint(root/"study.json")
            and audit["manifest_sha256"]==journal.fingerprint(folder/"meta.json"),"H192 archive")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    exe = tail_motor.verified(root.parent/"setup-H144")
    results,starts = [],{}
    for i,(run,c,sc) in enumerate(zip(meta["runs"],lab.schedule(),audit["scores"],strict=True)):
        old = c["arm"]+".nvm"
        require(old==run["old"] and study["artifacts"][old]==run["before"]
                and run["count"]==10 and run["first"]==10*i, "motor origin")
        if old not in starts:
            starts[old] = tail_motor.header(root/old,run["before"])
        seq = rows[10*i:10*i+c["gate"]+1]
        require(len(seq)==c["gate"]+1 and all((r["trial"],r["slot"],r["arm"],r["cue"],r["task"],
                r["external"]) == (i,j,c["arm"],c["cue"],c["task"],lab.demonstration(c["cue"],j))
                for j,r in enumerate(seq)), "presentation")
        x = explore(starts[old],exe,seq)
        require(sc["trial"]==i and x["observed"]==sc["slots"][0] and
                seq[-1]["sent"]==seq[-1]["net"]["keys"],"first free choice")
        x.update(shared=shared(x["ranks"]),single=singly(x["ranks"],x["profiles"]),trial=i,**c)
        results.append(x)
        print(i,c["arm"],c["task"],"".join(c["cue"]),x["observed"],x["possible"],
              x["quiet"],x["tie"],flush=True)
    require(len(results)==44 and len(rows)==440,"coverage")
    return dict(protocol="H194",recording=audit["manifest_sha256"],audit=journal.fingerprint(folder/"audit.json"),
                source=journal.fingerprint(Path(__file__)),motor=tail_motor.receipt(exe.parent),
                rates=journal.fingerprint(Path(rates.__file__)),ports=PORTS,results=results)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.is_symlink() and
            not args.output.resolve().is_relative_to(args.archive.resolve()), "preserve recording")
    args.output.parent.mkdir(exist_ok=True,parents=True)
    data = journal.compact(measure(args.archive.resolve()))
    with args.output.open("x") as stream:
        stream.write(data)
    print(journal.fingerprint(args.output))
