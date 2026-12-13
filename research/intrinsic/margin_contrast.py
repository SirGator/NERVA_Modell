"""H266. Retain the directional difference in local support and compare its reflection."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import local_margins as m


def contrast(left,right):
    require(2<=left<=16 and 2<=right<=16,"outside context limits")
    return 2+max(left-right,0),2+max(right-left,0)


def narrow(hits,bounds,widths):
    """Keep offsets, not just template presence. Both sides must fit at the same offset."""
    kept=[]
    for hit,limits in zip(hits,bounds,strict=True):
        groups=[]
        for offsets,values,(l,r) in zip(hit["offsets"],limits,widths,strict=True):
            groups.append([d for d,(a,b) in zip(offsets,values,strict=True) if a>=l and b>=r])
        if all(groups):
            kept.append(dict(unit=hit["unit"],offsets=groups))
    return kept


def prior(base,tag,course):
    path=base/tag/"results.json"
    old=m.ref.k.read(path)
    require(old["protocol"]==tag and old["course"]==course and old["audits"]==
            {t:m.SHA(base/t/"tests/audit.json") for t in m.STUDIES},"changed prior source")
    return old


def calculate(base):
    lesson,model=m.factors.lesson(base/"H248")
    fields=m.Fields(model)
    first,second=(prior(base,tag,lesson["course"]) for tag in ("H264","H265"))
    require(len(second["settings"])==8 and first["cache"].keys()==second["cache"].keys(),"prior coverage")
    settings={}
    for name,pairs in second["settings"].items():
        direct=tuple(contrast(l,r) for l,r in pairs)
        settings[name]=direct
        settings["mirror/"+name]=tuple((r,l) for l,r in direct)
    verified,cache,records,tables=0,{},{},{}
    for tag in m.STUDIES:
        rows,trials=m.load(base/tag,lesson["course"])
        for r in rows:
            key=r["sensor"]
            if key in cache:
                continue
            frame=m.raster(base/tag/"tests",r)<=71
            hits=fields.read(frame,m.BASE)
            bounds=fields.bounds(frame,hits)
            require(hits==second["cache"][key]["base"],"wrong baseline")
            for source in (first,second):
                for name,widths in source["settings"].items():
                    require(narrow(hits,bounds,widths)==source["cache"][key][name],"extent mismatch")
                    verified+=1
            cache[key]={name:narrow(hits,bounds,widths) for name,widths in settings.items()}
        records[tag]=m.assess(rows,trials,cache,model["outputs"])
        tables[tag]=m.summary(records[tag],settings)
        print(tag,tables[tag]["H257/group/unique"],flush=True)
    require(cache.keys()==first["cache"].keys(),"skipped sensor")
    return dict(protocol="H266",course=lesson["course"],settings=settings,verified=verified,
                plan=m.SHA(Path(__file__).with_name("H266.md")),code=m.SHA(Path(__file__)),
                shared={p.__name__:m.SHA(Path(p.__file__)) for p in (m,m.old,m.ref,m.factors)},
                prior={tag:m.SHA(base/tag/"results.json") for tag in ("H264","H265")},
                records=records,summary=tables,cache=cache)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    base=cli.parse_args().archive.resolve()
    out=base/"H266"
    require(not out.exists(),"use an unoccupied destination")
    result=calculate(base)
    out.mkdir(mode=0o700)
    journal.store(out/"results.json",result)
    print(m.SHA(out/"results.json"))
