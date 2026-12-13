"""H198. Attribute repetitions and the first wrong key to the learned visual pathway."""
import argparse
from collections import Counter
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import feedback_prepare as prep, local_motor as m, terminal_audit as k
from .sequence_origin import archive


def unique_other(bins,remove):
    """Winner among unchanged ports, ignoring the single port receiving the local volley."""
    ranks = {}
    for p,key in enumerate(k.PORTS):
        if key==remove:
            continue
        ticks = [j for j,b in enumerate(bins) if b["motor"][p]]
        if ticks:
            ranks[key] = (len(ticks),-ticks[0],sum(b["motor_arrivals"][p] for b in bins))
    best = [k for k,v in ranks.items() if v==max(ranks.values())]
    return best[0] if len(best)==1 else None


def first_error(own,goal):
    """Only physically sent actions form a prefix. Never follow a changed action."""
    matched = 0
    for r in own:
        require(r["role"]=="own","blocked choice")
        old,alternative = r["keys"]["coupled"],r["keys"]["muted"]
        require(r["sent"]==([] if old is None else [old]),"actual key")
        if old is None:
            continue
        needed = goal[matched] if matched<len(goal) else None
        if old!=needed:
            return dict(trial=r["trial"],i=r["i"],status="wrong" if needed else "extra",prefix=matched,
                        actual=old,alternative=alternative,needed=needed,correctable=needed is not None and needed==alternative,
                        repeated=r["copy"]==old,fired=r["fired"],other=r["other"])
        matched += 1
    return dict(trial=own[0]["trial"],status="exact" if matched==len(goal) else "incomplete",prefix=matched)


def summarize(rows):
    out = m.summarize(rows)
    own = [r for r in rows if r["role"]=="own"]
    copies = [r for r in own if r["copy"] is not None]
    changed = [r for r in copies if r["changed_choice"]]
    repeats = {key:sum(r["copy"]==r["keys"][key] for r in copies) for key in ("coupled","muted")}
    toward = sum(r["copy"]==r["keys"]["coupled"] for r in changed)
    away = sum(r["copy"]==r["keys"]["muted"] for r in changed)
    require(repeats["coupled"]-repeats["muted"]==toward-away,"change accounting")
    out.update(copies=len(copies),repeated=repeats,toward=toward,away=away,other_changes=len(changed)-toward-away)
    errors = []
    for trial in sorted({r["trial"] for r in own}):
        seq = [r for r in own if r["trial"]==trial]
        errors.append(first_error(seq,k.COMMANDS[seq[0]["task"]%2]))
    out.update(first=errors,status=dict(Counter(e["status"] for e in errors)),
               repaired=sum(e.get("correctable",False) for e in errors))
    return out


def measure(root,phase):
    study = prep.verify(root)
    dest = root.parent/"setup-H135-checked"
    require(k.read(dest/"build.json")==m.provenance(dest),"motor implementation")
    runs,audit,rows = archive(root,phase)
    train = phase=="train"
    require(len(rows)==(272 if train else 408),"coverage")
    results = []
    for run in runs:
        first,n,tick = run["first"],run["count"],run["tick"]
        require(first==len(results) and n==(68 if train else 17)
                and run["binary"]==("coupled/balanced" if train else "coupled/hold")
                and audit["endpoints"][run["save"]]["sha256"]==run["after"],"checkpoint")
        initial = m.motors(root/run["old"],run["before"],tick,k.N)
        end = m.motors(root/run["save"],run["after"],tick+32*n,k.N)
        batch = rows[first:first+n]
        reports = m.replay(dest,run,batch,initial,end,train,True)
        for row,r in zip(batch,reports,strict=True):
            r["copy"] = next(iter(row["executed"]),None)
            r["other"] = None
            if len(r["fired"])==1:
                port, = r["fired"]
                r["other"] = unique_other(row["net"]["bins"],port)
                for key in r["keys"].values():
                    if key is not None and key!=port:
                        require(key==r["other"],"another port outranked the unique winner")
            results.append(r)
    require(len(results)==len(rows),"motor coverage")
    arms = {arm:summarize([r for r in results if r["arm"]==arm]) for arm in audit["arms"]}
    for arm,a in arms.items():
        print(arm,a["copies"],a["repeated"],a["toward"],a["away"],a["other_changes"],
              a["letters"]["correct"],a["status"],a["repaired"])
    return dict(protocol="H198",phase=phase,source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H198.md")),model=study["reference"],
                build=m.provenance(dest),analysis=journal.fingerprint(Path(m.__file__)),
                recording=audit["manifest_sha256"],audit=journal.fingerprint(root/phase/"audit.json"),
                results=results,arms=arms)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root,output = args.archive.resolve(),args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            not output.is_relative_to(root),"preserve input")
    output.parent.mkdir(exist_ok=True,parents=True)
    data = journal.compact(measure(root,args.phase))
    with output.open("x") as stream:
        stream.write(data)
    print(journal.fingerprint(output))
