"""H264. Estimate per-group support from unlabelled observations, then score archived imagery."""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import contact_context as old, shift_audit as ref, role_factors as factors
from .sequence_origin import archive, raster

STUDIES=("H249","H252","H255","H257","H261","H262")
BASE=((2,2),)*4
SHA=journal.fingerprint


def preserve(observations):
    """Use every group placement of every complete match. Input has no task or output fields."""
    margins=[(16,16)]*4
    seen=[0]*4
    for hits in observations:
        for hit in hits:
            require(len(hit)==4 and all(hit),"missing placement")
            for g,places in enumerate(hit):
                for left,right in places:
                    require(2<=left<=16 and 2<=right<=16,"outside baseline support")
                    x,y=margins[g]
                    margins[g]=min(x,left),min(y,right)
                    seen[g]+=1
    return tuple(m if n else (2,2) for m,n in zip(margins,seen,strict=True)),seen


def variants(limits):
    return dict(base=BASE,symmetric=tuple((min(l,r),)*2 for l,r in limits),
                left=tuple((l,2) for l,r in limits),right=tuple((2,r) for l,r in limits),local=limits)


class Fields:
    def __init__(self,m):
        self.full=m["full"].reshape(-1,800,1280)
        self.y,self.x=np.divmod(np.flatnonzero(m["mask"]),1280)
        self.groups=ref.optical.partition(self.y,self.x,32)
        require(list(map(len,self.groups))==[3240,38,371,27],"unexpected mask")
        self.arrays={}

    def read(self,frame,widths):
        if widths not in self.arrays:
            parts=[]
            for ids,(left,right) in zip(self.groups,widths,strict=True):
                x=self.x[ids,None]+np.arange(-left,right+1)
                valid=(x>=0)&(x<1280)
                parts.append(np.unique((1280*self.y[ids,None]+x)[valid]))
            indices=np.concatenate(parts)
            y,x=np.divmod(indices,1280)
            groups=np.split(np.arange(len(indices)),np.cumsum(list(map(len,parts)))[:-1])
            self.arrays[widths]=(self.full[:,y,x],y,x,groups)
        return ref.placements(frame,*self.arrays[widths],64)

    def bounds(self,frame,hits):
        limits=[]
        for match in hits:
            template=self.full[match["unit"]]
            groups=[]
            for ids,places in zip(self.groups,match["offsets"],strict=True):
                groups.append([tuple(old.extent(frame,template,self.y[ids],self.x[ids],d,sign,16)
                                    for sign in (-1,1)) for d in places])
            limits.append(groups)
        return limits


def load(root,course):
    _,audit,rows=archive(root,"tests")
    require(ref.k.read(root/"study.json")["parent"]["sha256"]==course,"changed lesson")
    trials=audit["arms"]["joined"]["trials"]
    joined=[r for r in rows if r["arm"]=="joined"]
    require(len(joined)==17*len(trials) and all(r["trial"]==trials[i//17]["trial"] and
            r["slot"]==i%17 for i,r in enumerate(joined)),"wrong joined stream")
    return joined,trials


def calibrate(root,fields,rows):
    require(len(rows)==136,"calibration coverage")
    seen={}
    for r in rows:
        key=r["sensor"]
        if key not in seen:
            frame=raster(root/"tests",r)<=71
            seen[key]=fields.bounds(frame,fields.read(frame,BASE))
    return preserve(seen[r["sensor"]] for r in rows)


def assess(rows,trials,cache,outputs):
    records=[]
    for j,t in enumerate(trials):
        batch=rows[17*j:17*(j+1)]
        require(t["verified_start"] and t["first_free"]==(batch[9]["sent"]==[t["expected"]]),
                "unverified listing or response")
        for r in batch[:11 if t["first_free"] else 10]:
            k=r["slot"]
            stage,target=("before",None) if k<9 else (("question",t["expected"]) if k==9 else ("after","quiet"))
            table={}
            for variant,hits in cache[r["sensor"]].items():
                proposed={out for h in hits for out in outputs[h["unit"]]}
                table[variant]=dict(outputs=sorted(proposed),category=ref.optical.classify(proposed,target))
            records.append(dict(trial=t["trial"],i=r["i"],sensor=r["sensor"],stage=stage,
                                target=target,readouts=table))
    return records


def summary(records,settings):
    counts={}
    for r in records:
        for key in settings:
            dest=counts.setdefault(key,{}).setdefault(r["stage"],Counter())
            dest[r["readouts"][key]["category"]]+=1
    return counts


def calculate(base):
    lesson,m=factors.lesson(base/"H248")
    fields=Fields(m)
    calibration=base/"H249"
    limits,counts=calibrate(calibration,fields,load(calibration,lesson["course"])[0])
    settings=variants(limits)
    print("limits",limits,counts,flush=True)
    records,cache,tables={}, {}, {}
    for tag in STUDIES:
        root=base/tag
        rows,trials=load(root,lesson["course"])
        for r in rows:
            key=r["sensor"]
            if key not in cache:
                frame=raster(root/"tests",r)<=71
                cache[key]={name:fields.read(frame,widths) for name,widths in settings.items()}
            states=cache[key]
            if tag=="H249":
                require(all(s==states["base"] for s in states.values()),"calibration changed")
            if tag in ("H261","H262"):
                require(states["base"]==r["net"]["displacement"]["matches"],"baseline differs")
        records[tag]=assess(rows,trials,cache,m["outputs"])
        tables[tag]=summary(records[tag],settings)
        print(tag,len(rows),len(cache),tables[tag]["local"],flush=True)
    return dict(protocol="H264",course=lesson["course"],settings=settings,placements=counts,
                plan=SHA(Path(__file__).with_name("H264.md")),code=SHA(Path(__file__)),
                shared={p.__name__:SHA(Path(p.__file__)) for p in (old,ref,factors)},
                audits={tag:SHA(base/tag/"tests/audit.json") for tag in STUDIES},cache=cache,
                records=records,summary=tables)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    base=cli.parse_args().archive.resolve()
    out=base/"H264"
    require(not out.exists(),"use an unoccupied destination")
    result=calculate(base)
    out.mkdir(mode=0o700)
    journal.store(out/"results.json",result)
    print(SHA(out/"results.json"))
