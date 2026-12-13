"""H239. Verify local changes, visual responses and held-out predictions without motor access."""
import argparse
import os
from pathlib import Path
import numpy as np

from observatory import journal
from .audit import require
from . import folder_build as lab, folder_lines, live_contacts, optical_successor, terminal_audit as k
from .hundred_controls import memory_limit
from .sequence_origin import raster


def grid(folder,key):
    rgb=k.pixels(folder,key).translate(k.ATTENUATE)
    return np.frombuffer(rgb,np.uint8).reshape(800,1280,3).sum(2,dtype=np.int16)


def lesson(root,entries):
    """Teaching actions are checked here, after the new course is closed."""
    model,last,_=live_contacts.history(root/"start.nvm",lab.START)
    rows=k.h.lines(root/"course.jsonl")
    layer=lab.Source()
    observations=[]
    examples=[(e,f) for e in entries[:8]*2 for f in lab.FRAMES]
    for i,(r,(e,f)) in enumerate(zip(rows,examples,strict=True)):
        net=r["net"]
        require((r["i"],r["image"],r["t"])==(i,e[f],e[f+"_at"]),"course origin")
        gray=raster(root/"train",r)
        frame=optical_successor.observe(model.on,last,gray,net)
        require(layer.predict(gray,False,net)==net["source"],"independent course")
        detected=[k.PORTS[p] for p in net["source"]["prediction"]["optical"]]
        observations.append(dict(i=i,name=e["name"],field=f,detected=detected,active=frame["active"]))
        last=gray
    header=lab.a.header(root/"course.nvm")
    after,_,_=live_contacts.history(root/"course.nvm",lab.END)
    require(layer.snapshot()==header["source"] and np.array_equal(after.w,model.w)
            and np.array_equal(after.on,model.on),"stored contacts")
    return observations,lab.Source(header["source"])


def readout(layer,gray):
    result=layer.predict(gray,True)
    p=result["prediction"]
    return dict(fired=[k.PORTS[i] for i in p["fired"]],stop=result["quiet"]["connected"],
                familiar=p["familiar"],active=p["active"],
                missing={port:p["familiar"]-x for port,x in zip(k.PORTS,p["excite"],strict=True)})


def measure(root):
    study=lab.verify(root)
    meta,_=lab.calibration(root)
    folder=root/"setup"
    entries=meta["entries"]
    refs=folder_lines.references(folder,entries)
    observations,layer=lesson(root,entries)
    result=[]
    for e in entries:
        name=e["name"]
        expected=refs[name]["expected"]
        probes={key:readout(layer,grid(folder,e[key])) for key in
                ("initial","typed","listed","question","answer") if e[key] is not None}
        result.append(dict(name=name,expected=expected,**probes))
        print(name,*(str(v["fired"])+("/quiet" if v["stop"] else "") for v in probes.values()))
    limits=[]
    before=root.parent/"H237"
    _,audit,rows=lab.lib.archive(before,"tests")
    require(audit["replayed"] and len(rows)==272,"prior control")
    for r in rows:
        if r["slot"]<9:
            limits.append(dict(i=r["i"],task=r["task"],slot=r["slot"],
                               **readout(layer,raster(before/"tests",r))))
    return dict(protocol="H239",study=journal.fingerprint(root/"study.json"),
                script=journal.fingerprint(Path(__file__)),camera=study["camera"],
                course=observations,probes=result,prior=journal.fingerprint(before/"tests/audit.json"),
                controls=limits)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    args=cli.parse_args()
    root=args.archive.resolve()
    memory_limit(100_000_000)
    require(root.name=="H239","course")
    result=measure(root)
    with (root/"probe.json").open("x") as f:
        print(journal.compact(result),file=f)
    print(journal.fingerprint(root/"probe.json"))
