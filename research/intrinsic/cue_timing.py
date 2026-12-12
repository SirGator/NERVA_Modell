"""H154. Time-resolved changes to the local decay coefficients on H152 motor prefixes."""
import argparse
from itertools import product
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import dendrite, layout_study, tail_motor
from .long_audit import checked_lines
from .terminal_audit import PORTS, read


def currents(kind,bit,own,other):
    if kind=="pair":
        return (other if bit else own)["net"]["dendritic"]["current"]
    require(kind=="rate","condition")
    return [-1 if bit else 0]*len(PORTS)


def explore(kind,own,other,start,exe,index):
    # Reuse only common temporal prefixes. Keep all three windows, including
    # the two proposed but blocked internal decisions. No motor feedback.
    paths = {"":(start,[],[])}
    for j,(row,partner) in enumerate(zip(own,other,strict=True)):
        following = {}
        for prefix,(state,keys,charges) in paths.items():
            for bit in (0,1):
                name = prefix+str(bit)
                values = currents(kind,bit,row,partner)
                end,bins,key = dendrite.motor_window(state,exe,row,values)
                if kind=="pair" and "1" not in name:
                    require(([key] if key else [])==row["net"]["keys"] and
                            all(tail_motor.m.same_state(t[k],u[k])
                                for t,u in zip(bins,row["net"]["bins"],strict=True)
                                for k in ("current","motor","relay")), "unaltered prefix")
                charge = bins[0]["relay"][index]
                require(state["tail"][index]==charge,"unobserved first-tick input")
                following[name] = end,keys+[key],charges+[charge]
        paths = following
    return {name:dict(keys=keys,charges=charges) for name,(_,keys,charges) in paths.items()}


def totals(trials,kind):
    result = {}
    for bits in product("01",repeat=3):
        name = "".join(bits)
        different = [t for t in trials if t["original"]!=t["alternative"]]
        equal = [t for t in trials if t["original"]==t["alternative"]]
        result[name] = dict(
            changed=sum(t[kind][name]["keys"][2]!=t["original"] for t in trials),
            recovered=sum(t[kind][name]["keys"][2]==t["alternative"] for t in different),
            disrupted=sum(t[kind][name]["keys"][2]!=t["original"] for t in equal),
            copies=sum(t[kind][name]["keys"][2]==t["cue"] for t in trials),
            quiet=sum(t[kind][name]["keys"][2] is None for t in trials),
            charges=sorted({t[kind][name]["charges"][2] for t in trials}))
    return result


def measure(root):
    study = layout_study.verify(root)
    folder = root/"tests"
    meta,record = (read(folder/f) for f in ("meta.json","audit.json"))
    require(meta.get("completed") and meta["study"]==journal.fingerprint(root/"study.json")
            and record["replayed"] and record["manifest_sha256"]==journal.fingerprint(folder/"meta.json"),
            "source archive")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==288,"test size")
    initial = tail_motor.header(root/"start.nvm",study["parent"]["sha256"])
    exe = tail_motor.verified(root.parent/"setup-H144")
    trials = []
    for arm,_,i,task,cue in layout_study.schedule():
        own,other = (rows[6*j:6*j+3] for j in (i,i^1))
        for batch,expected in ((own,task),(other,task^1)):
            require(all(r["arm"]==arm and r["task"]==expected and r["cue"]==cue and
                        r["slot"]==j and not r["executed"] for j,r in enumerate(batch))
                    and not any(r["sent"] for r in batch[:2]),"unmatched pair")
        index = PORTS.index(cue[0])
        a,b = (next(iter(batch[2]["sent"]),None) for batch in (own,other))
        outcomes = {kind:explore(kind,own,other,initial,exe,index) for kind in ("pair","rate")}
        trials.append(dict(layout=arm,trial=i,cue=cue[0],original=a,alternative=b,
                           fired=[index in r["net"]["local"]["fired"] for r in own],**outcomes))
    report = {kind:totals(trials,kind) for kind in ("pair","rate")}
    print("different",sum(t["original"]!=t["alternative"] for t in trials))
    for k,outcomes in report.items():
        for name,val in outcomes.items():
            print(k,name,val)
    return dict(protocol="H154",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H154.md")),
                motor=tail_motor.receipt(exe.parent),manifest=record["manifest_sha256"],
                trials=trials,summary=report)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive")
    journal.store(args.output,measure(args.archive.resolve()))
