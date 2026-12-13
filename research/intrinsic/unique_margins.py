"""H265. Separate complete and group-only evidence for context in unambiguous locations."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import local_margins as m

SCOPES=("whole","group")
RULES=("all","unique")


def select(entries,rule):
    """Placements may differ by template even at the same offset. Keep all at a shared offset."""
    require(rule in RULES,"unknown selection rule")
    if not entries or (rule=="unique" and len({d for _,d in entries})!=1):
        return None
    return tuple(min(pair[k] for pair in entries.values()) for k in (0,1))


def evidence(fields,frame):
    """No label, port, time or prior choice is available here."""
    matches=fields.read(frame,m.BASE)
    complete={hit["unit"]:hit["offsets"] for hit in matches}
    templates,y,x,groups=fields.arrays[m.BASE]
    steps={scope:[] for scope in SCOPES}
    unit_sets=[]
    for g,(ids,sites) in enumerate(zip(fields.groups,groups,strict=True)):
        local=m.ref.placements(frame,templates,y,x,[sites],64)
        unit_sets.append({hit["unit"] for hit in local})
        all_values={}
        for hit in local:
            unit=hit["unit"]
            places,=hit["offsets"]
            if unit in complete:
                require(places==complete[unit][g],"shift mismatch")
            for d in places:
                limit=tuple(m.old.extent(frame,fields.full[unit],fields.y[ids],fields.x[ids],d,sign,16)
                            for sign in (-1,1))
                require(min(limit)>=2,"lost baseline")
                all_values[unit,d]=limit
        steps["group"].append(all_values)
        steps["whole"].append({k:v for k,v in all_values.items() if k[0] in complete})
    require(set.intersection(*unit_sets)==set(complete),"incomplete intersection")
    return steps


def estimate(samples,scope,rule):
    require(scope in SCOPES,"unknown observation scope")
    margins=[(16,16)]*4
    counts=[0]*4
    for sample in samples:
        require(len(sample[scope])==4,"incomplete field")
        for g,entries in enumerate(sample[scope]):
            limit=select(entries,rule)
            if limit is not None:
                counts[g]+=1
                margins[g]=tuple(map(min,margins[g],limit))
    return tuple(b if n else (2,2) for b,n in zip(margins,counts,strict=True)),counts


def calibrate(base,fields,course):
    cache,samples={},[]
    settings,counts={},{}
    for tag,n in (("H249",136),("H257",204)):
        rows,_=m.load(base/tag,course)
        require(len(rows)==n,"coverage")
        for r in rows:
            key=r["sensor"]
            if key not in cache:
                cache[key]=evidence(fields,m.raster(base/tag/"tests",r)<=71)
            samples.append(cache[key])
        for scope in SCOPES:
            for rule in RULES:
                name=tag+"/"+scope+"/"+rule
                settings[name],counts[name]=estimate(samples,scope,rule)
                print(name,settings[name],counts[name],flush=True)
    return settings,counts


def calculate(base):
    lesson,model=m.factors.lesson(base/"H248")
    fields=m.Fields(model)
    settings,counts=calibrate(base,fields,lesson["course"])
    cache,records,summary={},{},{}
    for tag in m.STUDIES:
        rows,trials=m.load(base/tag,lesson["course"])
        for r in rows:
            key=r["sensor"]
            if key not in cache:
                frame=m.raster(base/tag/"tests",r)<=71
                choices={b:fields.read(frame,b) for b in set(settings.values())|{m.BASE}}
                cache[key]={name:choices[b] for name,b in settings.items()}
                cache[key]["base"]=choices[m.BASE]
            if tag in ("H261","H262"):
                require(cache[key]["base"]==r["net"]["displacement"]["matches"],"baseline differs")
        records[tag]=m.assess(rows,trials,cache,model["outputs"])
        summary[tag]=m.summary(records[tag],dict(settings,base=m.BASE))
        print(tag,summary[tag]["H257/group/unique"],flush=True)
    return dict(protocol="H265",course=lesson["course"],settings=settings,counts=counts,
                plan=m.SHA(Path(__file__).with_name("H265.md")),code=m.SHA(Path(__file__)),
                shared={p.__name__:m.SHA(Path(p.__file__)) for p in (m,m.old,m.ref,m.factors)},
                audits={tag:m.SHA(base/tag/"tests/audit.json") for tag in m.STUDIES},
                records=records,summary=summary,cache=cache)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    base=cli.parse_args().archive.resolve()
    out=base/"H265"
    require(not out.exists(),"use an unoccupied destination")
    result=calculate(base)
    out.mkdir(mode=0o700)
    journal.store(out/"results.json",result)
    print(m.SHA(out/"results.json"))
