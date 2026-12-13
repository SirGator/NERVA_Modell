"""Read-only comparison of H218 prefixes with H217 guest trials and all free pauses.

python -B -m intrinsic.guest_prefix "$INTR"
"""
import argparse
from collections import Counter
from pathlib import Path

from observatory import journal
from . import prediction_prefix as replay
from .audit import require
from .sequence_origin import archive
from .terminal_audit import PORTS, TICKS, pixels, read


def pause(row):
    """Distinguish no motor spikes from a tie after all three decoder criteria."""
    net = row["net"]
    require(row["role"] == "own" and row["sent"] == net["keys"] == [], "not a free pause")
    channels = replay.motor(net,row["executed"],net["prediction"]["relay"])
    top = {k:[v["count"],v["first"],v["arrivals"]] for k,v in channels.items()
           if v["rank"] == 1 and v["count"]}
    require(not top or len(top) >= 2, "unique winner suppressed")
    return dict(i=row["i"],arm=row["arm"],task=row["task"],slot=row["slot"],
                impulses=sum(net["motor"]),active=sum(v>0 for v in net["motor"]),
                reason="tie" if top else "silent",leaders=top)


def compare(parent):
    root,old = parent/"H217",parent/"H211"
    path = parent/"setup-H218/results.json"
    runs,audit,rows = archive(root,"tests")
    _,_,train = archive(old,"train")
    result = read(path)
    require(audit["windows"] == len(rows) == 216 and audit["trials"] == len(runs) == 24
            and result["protocol"] == "H218" and result["study"] == journal.fingerprint(root/"study.json")
            and result["training"] == journal.fingerprint(old/"train/audit.json")
            and result["course"] == journal.fingerprint(root/"course.json")
            and result["start"]["sha256"] == journal.fingerprint(root/"course.nvm")
            and result["source"] == journal.fingerprint(Path(replay.__file__))
            and result["plan"] == journal.fingerprint(Path(__file__).with_name("H218.md")), "archive identity")
    groups = replay.examples([r for r in train if r["arm"]=="clean" and r["role"]=="observe"])
    cases = result["cases"]
    require(len(cases)==6 and {(c["arm"],c["task"]) for c in cases}
            == {(a,t) for a in ("silent","exact","tolerant") for t in groups}, "six Show cases")
    totals,matched = Counter(),[]
    for case in cases:
        arm,task = case["arm"],case["task"]
        guest = [r for r in rows if (r["arm"],r["task"]) == (arm,task)]
        require(len(guest)==9 and runs[guest[0]["trial"]]["before"]==result["start"]["sha256"],
                "different initial state")
        indices = []

        def observe(sensor, previous):
            slot = len(indices)
            row = guest[slot]
            demo = groups[task][max(0,slot-1)]
            net = row["net"]
            tick = result["start"]["tick"] + slot*TICKS
            require(row["slot"]==slot and row["role"]==("own" if slot else "preview")
                    and net["start"]==tick*10000+1 and net["end"]==(tick+TICKS)*10000
                    and row["executed"]==previous and row["sent"]==(net["keys"] if slot else [])
                    and row["sensor"]==sensor, f"guest history at {row['i']}")
            for field in ("image","sensor"):
                require(pixels(old/"train",demo[field])==pixels(root/"tests",row[field]),
                        f"{field} at {row['i']}")
            # motor checks all received copy bits and relay times, and returns all
            # 29 channels' spike times, core arrivals per tick, ranks and relay times.
            channels = replay.motor(net, previous, net["prediction"]["relay"])
            for b in net["bins"]:
                for key in ("copy","motor","relay","motor_arrivals"):
                    totals[key] += sum(b[key])
            indices.append(row["i"])
            return dict(keys=net["keys"], prediction=net["prediction"], tick=tick,
                        local=net["local"], channels=channels)

        actual = replay.prefix(groups[task],observe)
        require(case==dict(arm=arm,task=task,**actual),f"prefix mismatch {arm}/{task}")
        matched.append(dict(arm=arm,task=task,indices=indices,stop=actual["stop"]))
    own = [r for r in rows if r["role"]=="own"]
    require(len(own)==192, "free window count")
    pauses = [pause(r) for r in own if not r["sent"]]
    n = sum(len(c["indices"]) for c in matched)
    return dict(guest=journal.fingerprint(root/"tests/audit.json"),prefix=journal.fingerprint(path),
                cases=matched,windows=n,ticks=n*TICKS,ports=len(PORTS),totals=dict(totals),
                free=len(own),pauses=pauses)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    print(journal.compact(compare(cli.parse_args().archive.resolve())))
