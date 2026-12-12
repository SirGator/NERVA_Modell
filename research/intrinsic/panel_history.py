"""H163. Re-evaluate only measured desktop variants with a common action history."""
import argparse
from collections import defaultdict
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from .audit import require
from . import duration_study as lab, hundred, terminal_audit as k
from .long_audit import checked_lines
from .hundred_audit import exact

TOP = 27*1280*3
SCROLL = frozenset(("209791d1a6f1bc1f42d956433035c25ab323243eb77731b6e810cc880d1710ba",
                    "3ae5ffda46e5544e826266d8120149c83646771ace55aec55e20db8c467bf772"))


def scrollbar(a,b,sensor):
    """Post hoc check restricted to the two observed blank desktops of trial 94."""
    x,y = (np.frombuffer(raw,np.uint8).reshape(800,1280,3) for raw in (a,b))
    rows,cols = np.where((x!=y).any(2))
    require(len(rows)==(3601 if sensor else 6412) and
            (rows.min(),rows.max(),cols.min(),cols.max())==
            ((266,717,1036,1043) if sensor else (263,720,1033,1046)),
            "unexpected scrollbar difference")
    return len(rows)


def common(left,right):
    require(len(left)==len(right) and all(all(x[t]==y[t] for t in
            ("task","cue","preview","visible","slot","external","role"))
            for x,y in zip(left,right,strict=True)), "presentation mismatch")
    for i,(x,y) in enumerate(zip(left,right,strict=True)):
        require(x["executed"]==y["executed"],"mismatched history")
        if x["sent"]!=y["sent"]:
            return i+1
    return len(left)


def compare(root,study,run,seq,donor,tmp):
    folder = root/"tests"
    size = common(seq,donor)
    program,path = root/run["binary"],root/run["old"]
    require(journal.fingerprint(program)==study["artifacts"]["hold"] and
            journal.fingerprint(path)==run["before"],"wrong binary or origin")
    guard = hundred.budget(folder,k.N,study["dims"],0)
    output = []
    feedback = run["previous"]
    with hundred.process(program,k.N,path,tmp/"end.nvm",expected_tick=run["tick"]) as (info,query):
        for r,s in zip(seq[:size],donor[:size],strict=True):
            require(r["executed"]==feedback, "unexpected feedback")
            a,b = (k.pixels(folder,t["sensor"]) for t in (r,s))
            scroll = {r["image"],s["image"]}==SCROLL
            if scroll:
                require(r["slot"]==0 and 94 in (r["trial"],s["trial"]),"unreviewed display")
                pixels = scrollbar(a,b,True)
            else:
                require(a[TOP:]==b[TOP:],"changes below panel")
                pixels = sum(a[i:i+3]!=b[i:i+3] for i in range(0,TOP,3))
            journal.restore_frame(folder,s["sensor"],tmp/"view.ppm")
            net = query(tmp/"view.ppm",feedback)
            feedback = net["keys"] if r["role"]=="own" else []
            ref = r["net"]
            p = k.PORTS.index(r["cue"][0])
            output.append(dict(slot=r["slot"],pixels=pixels,scrollbar=scroll,original=r["sent"],new=feedback,
                proposal=net["keys"]!=ref["keys"],local=net["local"]["fired"]!=ref["local"]["fired"],
                core=any(t["core"]!=u["core"] for t,u in zip(net["bins"],ref["bins"],strict=True)),
                motor=any(t["motor"]!=u["motor"] for t,u in zip(net["bins"],ref["bins"],strict=True)),
                cue_current=[v["dendritic"]["current"][p] for v in (ref,net)],
                charge=[v["bins"][0]["relay"][p] for v in (ref,net)],same=exact(net,ref)))
            if r["sent"]!=feedback:
                break
    require(0<info["peak"]<guard["reserve"],"peak memory")
    return dict(trial=seq[0]["trial"],arm=run["arm"],source=donor[0]["trial"],
                common=size,trace=output,after=journal.fingerprint(tmp/"end.nvm"))


def measure(root):
    folder = root/"tests"
    study = lab.verify(root)
    report,meta = (k.read(folder/f) for f in ("audit.json","meta.json"))
    require(meta["completed"] and report["replayed"] and report["protocol"]==meta["protocol"]=="H161"
            and report["manifest_sha256"]==journal.fingerprint(folder/"meta.json")
            and meta["study"]==journal.fingerprint(root/"study.json"),"unverified tests")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    groups = defaultdict(list)
    for i,(run,c) in enumerate(zip(meta["runs"],lab.schedule(),strict=True)):
        seq = rows[run["first"]:run["first"]+run["count"]]
        require(seq[0]["trial"]==i and seq[0]["arm"]==c.arm and run["count"]==c.count,"trial")
        groups[c.task,c.cue,c.preview,c.visible].append((run,seq))
    require(len(groups)==36 and all(len(g)==3 for g in groups.values()),"grouping")
    results = []
    for group in groups.values():
        for run,seq in group:
            seen = set()
            for _,other in group:
                size = common(seq,other)
                inputs = tuple(r["sensor"] for r in other[:size])
                if inputs in seen or inputs==tuple(r["sensor"]for r in seq[:size]):
                    continue
                seen.add(inputs)
                def evaluate():
                    with TemporaryDirectory(dir=root.parent) as tmp:
                        return compare(root,study,run,seq,other,Path(tmp))
                result = evaluate()
                require(result==evaluate(),"nonreproducible comparison")
                results.append(result)
                print(result["trial"],result["source"],len(result["trace"]),
                      sum(t["original"]!=t["new"] for t in result["trace"]),flush=True)
    return dict(protocol="H163",tests=report["manifest_sha256"],
                source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H163.md")),results=results)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive")
    journal.store(args.output,measure(args.archive.resolve()))
