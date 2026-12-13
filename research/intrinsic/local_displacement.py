"""H253. Offline exact matches after a common or independent horizontal translation."""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import indent_study, role_factors as factors, role_study
from .sequence_origin import archive, raster

GAPS=(None,1,2,4,8,16,32,64,128,256)
RADII=(0,1,2,4,8,16,22,32,64,128)


def partition(y,x,gap):
    """Split at empty strips. Every pass starts with rows, also after a column split."""
    require(y.shape==x.shape and y.ndim==1 and y.size and (gap is None or gap>0),"empty partition")
    def split(ids):
        if gap is not None:
            for axis in (y,x):
                ordered=ids[np.argsort(axis[ids],kind="stable")]
                cuts=np.flatnonzero(np.diff(axis[ordered])>gap)+1
                if len(cuts):
                    for subset in np.split(ordered,cuts):
                        yield from split(subset)
                    return
        yield np.sort(ids)
    return list(split(np.arange(len(y))))


def limits(frame,templates,y,x,groups,radius):
    """Per-template maximum of group minima. radius+1 marks no match within range."""
    require(frame.ndim==2 and frame.dtype==templates.dtype==np.bool_ and templates.ndim==2
            and templates.shape[1]==len(y)==len(x) and radius>=0,"wrong comparison geometry")
    costs=np.zeros(len(templates),int)
    for ids in groups:
        a,b=y[ids],x[ids]
        # Never allow negative numpy indices or wraparound across the right edge.
        offsets=np.arange(max(-radius,-int(b.min())),min(radius,frame.shape[1]-1-int(b.max()))+1)
        placed=frame[a[:,None],b[:,None]+offsets]
        best=np.full(len(templates),radius+1)
        # Pad both sides identically in the last byte. Each byte comparison is exact.
        actual=np.packbits(placed,axis=0)
        expected=np.packbits(templates[:,ids],axis=1)
        for i,row in enumerate(expected):
            matching=np.all(actual==row[:,None],axis=0)
            if matching.any():
                best[i]=np.abs(offsets[matching]).min()
        costs=np.maximum(costs,best)
    return costs


def candidates(cost,outputs,radius):
    indices=np.flatnonzero(cost<=radius).tolist()
    values={s for i in indices for s in outputs[i]}
    return indices,values


def classify(values,expected):
    if not values:
        return "absent"
    if len(values)>1:
        return "competing"
    return "only_expected" if values=={expected} else "other"


def study(root):
    source=role_study if root.name=="H249" else indent_study
    manifest=source.verify(root)
    _,audit,rows=archive(root,"tests")
    trials=audit["arms"]["joined"]["trials"]
    rows=[r for r in rows if r["arm"]=="joined"]
    require(len(rows)==136 and len(trials)==8 and audit["windows"]==17*audit["trials"] and
            audit["screens"]["matching_task_band"]==audit["windows"],"incomplete coverage")
    for trial in trials:
        part=trial["episode"]
        batch=rows[part*17:(part+1)*17]
        require(all(r["episode"]==part and r["trial"]==trial["trial"] and r["slot"]==j
                    and r["task"]==(8 if j<9 else trial["task"]) for j,r in enumerate(batch)),
                "nonmatching trial")
        for r in batch:
            if r["slot"]<9:
                stage,target="before",None
            elif r["slot"]==9:
                stage,target="question",trial["expected"]
            elif trial["primary"]:
                stage,target="retained","quiet"
            else:
                stage,target="following_error",None
            yield r,stage,target,manifest["parent"]["sha256"]


def calculate(base):
    lesson,model=factors.lesson(base/"H248")
    y,x=np.divmod(np.flatnonzero(model["mask"]),1280)
    layouts={str(g or "global"):partition(y,x,g) for g in GAPS}
    groups={key:[dict(count=int(ids.size),xmin=int(x[ids].min()),xmax=int(x[ids].max()),
                      ymin=int(y[ids].min()),ymax=int(y[ids].max())) for ids in parts]
            for key,parts in layouts.items()}
    templates=model["images"]
    outputs=model["outputs"]
    cache,counts,records={}, {}, []
    for name in ("H249","H252"):
        folder=base/name/"tests"
        for r,stage,target,origin in study(base/name):
            require(origin==lesson["course"],"wrong course")
            sensor=r["sensor"]
            if sensor not in cache:
                frame=raster(folder,r)<=71
                distances={key:limits(frame,templates,y,x,parts,max(RADII))
                           for key,parts in layouts.items()}
                require(all(np.all(cost<=distances["global"]) for cost in distances.values()),
                        "common translation must also match locally")
                cache[sensor]=distances
            book=name if name=="H249" else ("plain" if r["episode"]<4 else "indented")
            binding=r["net"]["binding"]
            observed={factors.PORTS[i] for i in binding["fired"]}
            if binding["quiet"]:
                observed.add("quiet")
            for key,cost in cache[sensor].items():
                exact,active=candidates(cost,outputs,0)
                require(len(exact)==binding["hits"] and active==observed and binding["connected"]
                        and not binding["learn"],"zero shift disagrees with observation")
                levels=counts.setdefault(key,{}).setdefault(book,{}).setdefault(stage,{})
                for d in RADII:
                    hits,values=candidates(cost,outputs,d)
                    tally=levels.setdefault(str(d),Counter())
                    tally[classify(values,target)]+=1
                    tally["multiple_templates"]+=int(len(hits)>1)
                    tally["total"]+=1
            records.append(dict(study=name,i=r["i"],slot=r["slot"],sensor=sensor,stage=stage,
                                expected=target,observed=sorted(observed)))
        print(name,len(records),len(cache),flush=True)
    return dict(protocol="H253",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H253.md")),lesson=lesson["course"],
                audits={n:journal.fingerprint(base/n/"tests/audit.json") for n in ("H249","H252")},
                maximum=max(RADII),outputs=outputs,groups=groups,records=records,counts=counts,
                distances={s:{k:v.tolist() for k,v in values.items()} for s,values in cache.items()})


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    base=cli.parse_args().archive.resolve()
    out=base/"H253"
    require(not out.exists(),"use a new destination")
    result=calculate(base)
    out.mkdir(mode=0o700)
    journal.store(out/"results.json",result)
    print(journal.fingerprint(out/"results.json"))
