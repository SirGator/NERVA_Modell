"""H204. Compare the learned masks, actual motor traces and single-window forks."""
import argparse
import os
from pathlib import Path
import numpy as np
from observatory import journal
from .audit import require
from . import live_provisional as study, live_contacts as optical, local_motor as motor
from . import terminal_audit as k
from .own_effect import local
from .sequence_origin import archive


def distance(value):
    """Minimum aligned changes in steps of sixteen to cross the integer threshold."""
    return (value-8)//16+1 if value>=8 else (8-value+15)//16


def effect(w,on,active,copied):
    x = np.zeros(w.shape[1],bool)
    x[active] = True
    require(np.all((w==1) | (on==(w>=2))),"invalid hysteresis state")
    missing = (w>0) & ~on
    inside = np.count_nonzero(missing & x,axis=1)
    outside = np.count_nonzero(missing & ~x,axis=1)
    before,after = local(w>0,active,copied),local(on,active,copied)
    altered = {}
    for i,(b,a) in enumerate(zip(before["drive"],after["drive"],strict=True)):
        require(a-b==16*(outside[i]-inside[i]),"inconsistent drive difference")
        if (b>=8)!=(a>=8):
            toward = int(inside[i] if b>=8 else outside[i])
            require(distance(a)<=toward and distance(b)<=toward,"insufficient changes")
            altered[k.PORTS[i]] = dict(base=b,live=a,active=int(inside[i]),absent=int(outside[i]),
                                       to_base=distance(a),to_live=distance(b))
    return before,after,altered


def replay(root,phase,dest):
    runs,audit,rows = archive(root,phase)
    reports = []
    for run in runs:
        n,first,t = run["count"],run["first"],run["tick"]
        require(first==len(reports) and audit["endpoints"][run["save"]]["sha256"]==run["after"],
                "run identity")
        initial = motor.motors(root/run["old"],run["before"],t,k.N)
        end = motor.motors(root/run["save"],run["after"],t+32*n,k.N)
        reports.extend(motor.replay(dest,run,rows[first:first+n],initial,end,phase=="train",True))
    require(len(reports)==len(rows)==(272 if phase=="train" else 408),"coverage")
    return rows,reports,runs


def compare(model,base,live,learn):
    diff = dict(through=0,first_drive=None,flips=[],proposal=None,sent=None)
    for (old,report),(row,other) in zip(base,live,strict=True):
        i = row["i"]
        require(all(row[key]==old[key] for key in ("i","executed","sensor","image","external","task","role")),
                "different histories")
        original,current = old["net"]["local"],row["net"]["local"]
        copied = k.PORTS.index(row["executed"][0]) if row["executed"] else None
        a,b,flips = effect(model.w,model.on,current["active"],copied)
        require(current["active"]==original["active"] and
                all(a[q]==original[q] and b[q]==current[q] for q in ("drive","fired")),"drive disagreement")
        if a["drive"]!=b["drive"] and diff["first_drive"] is None:
            diff["first_drive"] = i
        if not diff["flips"]:
            require(all(x["motor_arrivals"]==y["motor_arrivals"] for x,y in
                        zip(old["net"]["bins"],row["net"]["bins"],strict=True)) and
                    report["keys"]["muted"]==other["keys"]["muted"] and
                    report["spike_counts"]["muted"]==other["spike_counts"]["muted"],
                    "earlier motor difference")
        if flips:
            diff["flips"].append(dict(i=i,changed=flips,source=row["executed"],
                                      base=report,live=other))
        if learn:
            require(model.step(current["active"],copied) is current["confirmed"],"confirmation history")
        diff["through"] += 1
        if diff["proposal"] is None and old["net"]["keys"]!=row["net"]["keys"]:
            diff["proposal"] = i
        if old["sent"]!=row["sent"]:
            diff["sent"] = dict(i=i,base=old["sent"],live=row["sent"])
            break
    return diff


def measure(directory,phase):
    root,prior = directory/"H203",directory/"H199"
    proof = study.verify(root)
    dest = directory/"setup-H135-checked"
    require(k.read(dest/"build.json")==motor.provenance(dest) and
            proof["reference"]==journal.fingerprint(prior/"study.json"),"archived implementation")
    a,b,_ = replay(prior,phase,dest)
    c,d,runs = replay(root,phase,dest)
    train = k.read(root/"train/audit.json")
    require(train["replayed"],"unverified learning")
    pairs = {}
    if phase=="train":
        for arm in ("view","reset"):
            select = lambda rows, reports:[(r,v) for r,v in zip(rows,reports,strict=True) if r["arm"]==arm]
            pairs[arm] = compare(optical.LiveContacts(),select(a,b),select(c,d),True)
    else:
        for run in runs:
            arm,first = run["arm"],run["first"]
            last = int(arm[-1])*17
            change = train["first_change"][arm[:-1]].get("sent")
            key = arm+"-"+str(run["part"])
            if change and change["index"]<last:
                pairs[key] = dict(different_training=True)
                continue
            model,_,_ = optical.history(root/run["old"],run["tick"])
            pairs[key] = compare(model,list(zip(a,b,strict=True))[first:first+17],
                                 list(zip(c,d,strict=True))[first:first+17],False)
    return dict(protocol="H204", phase=phase, source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H204.md")),
                study=journal.fingerprint(root/"study.json"),motor=motor.provenance(dest),
                audits={p.name:journal.fingerprint(p/phase/"audit.json") for p in (prior,root)},
                pairs=pairs,windows=len(a)+len(c))


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root,output = args.archive.resolve(),args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent==root/"setup-H204"),"preserve archives")
    data = measure(root,args.phase)
    output.parent.mkdir(exist_ok=True,parents=True)
    with output.open("x") as f:
        f.write(journal.compact(data))
    print(data["windows"],journal.fingerprint(output))
