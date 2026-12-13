"""H259. Compare uniform horizontal context widths on the same recorded observations."""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import role_factors as factors, shift_audit as ref
from .sequence_origin import archive, raster

STUDIES=("H249","H252","H255","H257")
DIRECTIONS=("left","right","both")
WIDTHS=range(17)
GAPS=(32,128)
RADIUS=64


def extent(frame,template,y,x,d,sign,maximum):
    """Largest consecutive matching margin at this placement. Clip only at the source boundary."""
    for k in range(1,maximum+1):
        col=x+sign*k
        valid=(0<=col)&(col<frame.shape[1])
        a,b=y[valid],col[valid]
        if ((b+d<0)|(b+d>=frame.shape[1])).any() or not np.array_equal(
                frame[a,b+d],template[a,b]):
            return k-1
    return maximum


def widths(frame,full,y,x,groups,radius=RADIUS,maximum=16):
    require(frame.ndim==2 and full.shape[1:]==frame.shape and frame.dtype==full.dtype==np.bool_
            and radius>=0 and maximum>=0,"wrong comparison")
    hits=ref.placements(frame,full[:,y,x],y,x,groups,radius)
    limits={key:[-1]*len(full) for key in DIRECTIONS}
    for match in hits:
        i=match["unit"]
        for key in DIRECTIONS:
            limits[key][i]=maximum
        for ids,places in zip(groups,match["offsets"],strict=True):
            left,right=[],[]
            for d in places:
                for side,sign in ((left,-1),(right,1)):
                    side.append(extent(frame,full[i],y[ids],x[ids],d,sign,maximum))
            # The two sides of one group must use the SAME placement.
            for key,local in (("left",max(left)),("right",max(right)),
                              ("both",max(map(min,left,right)))):
                limits[key][i]=min(limits[key][i],local)
    return hits,limits


def response(bounds,outputs,width):
    result={value for k,values in zip(bounds,outputs,strict=True) if k>=width for value in values}
    return sorted(result)


def cases(root):
    _,audit,rows=archive(root,"tests")
    for t in audit["arms"]["joined"]["trials"]:
        j=t["trial"]
        batch=rows[17*j:17*(j+1)]
        require(len(batch)==17 and all(r["trial"]==j and r["arm"]=="joined" and r["slot"]==i
                for i,r in enumerate(batch)) and t["verified_start"] and t["first_free"]==
                (batch[9]["sent"]==[t["expected"]]),"question history")
        category={"H249":"crossed","H252":"indent" if t.get("indented") else "plain",
                  "H255":str(t.get("spaces")),"H257":t.get("group")}[root.name]
        for r in batch[:11 if t["first_free"] else 10]:
            step=r["slot"]
            stage,target=("before",None) if step<9 else (
                ("question",t["expected"]) if step==9 else ("after","quiet"))
            yield r,dict(study=root.name,case=category,trial=j,task=t["task"],i=r["i"],stage=stage,
                         sensor=r["sensor"],target=target)


def summary(records,bounds,outputs):
    counts={}
    for gap in GAPS:
        for side in DIRECTIONS:
            for width in WIDTHS:
                name=f"{gap}/{side}/{width}"
                tables=counts[name]={}
                for r in records:
                    values=response(bounds[r["sensor"]][str(gap)][side],outputs,width)
                    entry=tables.setdefault(r["stage"],Counter())
                    score=ref.optical.classify(set(values),r["target"])
                    entry[score]+=1
                    category=f'{r["study"]}/{r["case"]}/{r["stage"]}'
                    tables.setdefault(category,Counter())[score]+=1
    return counts


def calculate(base):
    lesson,m=factors.lesson(base/"H248")
    full=m["full"].reshape(-1,800,1280)
    y,x=np.divmod(np.flatnonzero(m["mask"]),1280)
    parts={gap:ref.optical.partition(y,x,gap) for gap in GAPS}
    records,bounds,locations=[],{},{}
    for name in STUDIES:
        root=base/name
        study=ref.k.read(root/"study.json")
        require(study["parent"]["sha256"]==lesson["course"],"wrong course")
        for r,item in cases(root):
            sensor=r["sensor"]
            if sensor not in bounds:
                frame=raster(root/"tests",r)<=71
                estimates={}
                for gap,groups in parts.items():
                    matches,estimates[str(gap)]=widths(frame,full,y,x,groups)
                    if gap==128:
                        locations[sensor]=matches
                bounds[sensor]=estimates
            if name in ("H255","H257"):
                obs=r["net"]["displacement"]
                require((obs["gap"],obs["radius"],obs["matches"])==(128,RADIUS,locations[sensor]),
                        "failed unexpanded comparison")
            records.append(item)
        print(name,len(records),len(bounds),flush=True)
    return dict(protocol="H259",plan=journal.fingerprint(Path(__file__).with_name("H259.md")),
                code=journal.fingerprint(Path(__file__)),course=lesson["course"],
                audits={n:journal.fingerprint(base/n/"tests/audit.json") for n in STUDIES},
                records=records,bounds=bounds,outputs=m["outputs"],
                summary=summary(records,bounds,m["outputs"]))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    base=cli.parse_args().archive.resolve()
    out=base/"H259"
    require(not out.exists(),"use an unoccupied destination")
    result=calculate(base)
    out.mkdir(mode=0o700)
    journal.store(out/"results.json",result)
    print(journal.fingerprint(out/"results.json"))
