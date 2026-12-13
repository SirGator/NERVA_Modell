"""H208. Counterfactual removal of the local copy deduction in free pauses only.

No action is sent. Every probe begins at the recorded motor state and is
discarded before the next sensory input. No alternative training is performed.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from .audit import require
from . import live_contacts as live, local_check, local_motor as m, terminal_audit as k
from .own_effect import local
from .sequence_origin import archive


def ranks(spikes, arrivals):
    """The existing decoder uses only core arrivals for its third comparison."""
    counts = spikes.sum(axis=0)
    scores = [(int(n), -int(first), int(inputs)) if n else (0,0,0)
              for n,first,inputs in zip(counts,spikes.argmax(axis=0),arrivals.sum(axis=0),strict=True)]
    return scores


def leaders(scores):
    best = max(scores)
    return [i for i,rank in enumerate(scores) if rank==best] if best[0] else []


def release(contacts, active, copied, measured):
    actual = local(contacts,active,copied)
    require(not actual["fired"] and all(measured[f]==v for f,v in actual.items()),
            "expected verified silent local pathway")
    if copied is None:
        return None, []
    drive = actual["drive"][copied]
    changed = local(contacts,active,copied,remove=True)
    require(changed["drive"][copied]==drive+128 and
            changed["fired"]==([copied] if -120<=drive<8 else []), "local threshold")
    return drive, changed["fired"]


def probe(dest, row, port, drive, fired, replay, j):
    data = replay["inputs"]
    tick = data["tick"]+j*m.TICKS
    learning = data["learning"]
    initial = data["initial"] if not j else replay["pairs"][j-1]["observed_end"]
    # No local cell fired in these original windows. Thus the uncoupled
    # branch is exactly the original, even with the new event list.
    window = dict(data["windows"][j],fired=fired)
    payload = dict(initial=initial, windows=[window], tick=tick, learning=learning, coupled=False)
    result, = json.loads(subprocess.check_output([dest/m.NAME], input=journal.compact(payload).encode()))
    actual = replay["pairs"][j]
    require(all(m.same_state(result[k],actual[k]) for k in ("observed","observed_end")),
            "original state or clock changed")
    last = m.anchor(tick+m.TICKS if learning else data["tick"])
    record = m.check_window(row,window,result,tick,False,learning,last)
    arrivals = np.asarray(window["arrivals"])
    scores = [ranks(m.matrix(result[key],"motor",1),arrivals) for key in ("observed","switched")]
    old,new = scores
    before,after = map(leaders,scores)
    key = record["keys"]["coupled"]
    require(len(before)!=1 and record["keys"]["muted"] is None and
            key==(k.PORTS[after[0]] if len(after)==1 else None), "decoder disagreement")
    require(all(a==b for i,(a,b) in enumerate(zip(old,new,strict=True)) if i!=port),
            "unrelated ranks changed")
    if key is not None and after[0]!=port:
        require(port is not None and len(before)==2 and set(before)=={port,after[0]}
                and new[port]<old[port], "unexpected tie break")
    return dict(i=row["i"], arm=row["arm"], copy=None if port is None else k.PORTS[port],
                local=drive, released=bool(fired), kind="tie" if before else "silent",
                spikes=sum(rank[0] for rank in old), leaders=[k.PORTS[i] for i in before],
                peak=max(old), copied_ranks=[s[port] for s in scores] if port is not None else None,
                alternative=key, changed_state=record["changed_state"])


def measure(root, phase, dest):
    runs,audit,rows = archive(root,phase)
    learn,provisional = phase=="train",root.name=="H203"
    history = live.history if provisional else local_check.history
    events,free,seen = [],0,0
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"motors.json"
        for run in runs:
            first,n,tick = run["first"],run["count"],run["tick"]
            require(first==seen and audit["endpoints"][run["save"]]["sha256"]==run["after"],
                    "recording coverage")
            batch = rows[first:first+n]
            start = m.motors(root/run["old"],run["before"],tick,k.N)
            end = m.motors(root/run["save"],run["after"],tick+m.TICKS*n,k.N)
            m.replay(dest,run,batch,start,end,learn,True,path)
            replay = k.read(path)
            model,_,_ = history(root/run["old"],tick)
            pending = run["previous"]
            for j,row in enumerate(batch):
                require(row["executed"]==pending and len(pending)<=1, "copy timing")
                copied = k.PORTS.index(pending[0]) if pending else None
                pending = row["sent"]
                measured = row["net"]["local"]
                fields = measured["active"]
                contacts = model.on if provisional else model.w>0
                actual = local(contacts,fields,copied)
                require(all(measured[key]==value for key,value in actual.items()), "local replay")
                if row["role"]=="own":
                    free += 1
                    require(row["sent"]==row["net"]["keys"], "blocked motor choice")
                    if not pending:
                        drive,fired = release(contacts,fields,copied,measured)
                        events.append(probe(dest,row,copied,drive,fired,replay,j))
                if learn:
                    if provisional:
                        model.step(fields,copied)
                    else:
                        model.advance(fields,copied)
            saved,_,_ = history(root/run["save"],tick+m.TICKS*n)
            require(np.array_equal(model.w,saved.w) and
                    (not provisional or np.array_equal(model.on,saved.on)), "local endpoint")
            seen += n
    require(seen==len(rows)==(272 if learn else 408) and free==(160 if learn else 384), "phase")
    return dict(audit=journal.fingerprint(root/phase/"audit.json"),windows=seen,states=len(runs),
                free=free, kinds=dict(Counter(e["kind"] for e in events)),
                copied=sum(e["copy"] is not None for e in events),
                released=sum(e["released"] for e in events),
                keys=dict(Counter(e["alternative"] for e in events if e["alternative"] is not None)),
                events=events)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root,output = args.archive.resolve(),args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent==root/"setup-H208"),"preserve archives")
    dest = root/"setup-H135-checked"
    require(k.read(dest/"build.json")==m.provenance(dest),"verified motor required")
    data = dict(protocol="H208",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H208.md")),motor=m.provenance(dest))
    for study in ("H199","H203"):
        data[study] = {}
        for phase in ("train","tests"):
            r = data[study][phase] = measure(root/study,phase,dest)
            print(study,phase,r["free"],r["kinds"],r["copied"],r["released"],r["keys"],flush=True)
    output.parent.mkdir(exist_ok=True,parents=True)
    with output.open("x") as stream:
        stream.write(journal.compact(data))
    print(journal.fingerprint(output))
