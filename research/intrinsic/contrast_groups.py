"""H266 follow-up. Reflect every subset after the original all-group mirror lost all responses."""
import argparse
from itertools import product
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import margin_contrast as control

m=control.m


def settings(prior):
    table={}
    for tag in ("H249","H257"):
        direct=prior["settings"][tag+"/group/unique"]
        require(len(direct)==4,"expected four groups")
        for flags in product((0,1),repeat=4):
            key=tag+"/"+''.join(map(str,flags))
            table[key]=tuple((r,l) if flag else (l,r)
                             for flag,(l,r) in zip(flags,direct,strict=True))
    return table


def calculate(base):
    path=base/"H266/results.json"
    previous=m.ref.k.read(path)
    lesson,model=m.factors.lesson(base/"H248")
    require(previous["course"]==lesson["course"] and previous["code"]==m.SHA(Path(control.__file__)),
            "changed source or checkpoint")
    fields=m.Fields(model)
    variants=settings(previous)
    cache,tables={},{}
    for study in m.STUDIES:
        rows,trials=m.load(base/study,lesson["course"])
        for row in rows:
            key=row["sensor"]
            if key not in cache:
                frame=m.raster(base/study/"tests",row)<=71
                hits=fields.read(frame,m.BASE)
                bounds=fields.bounds(frame,hits)
                choices={b:control.narrow(hits,bounds,b) for b in set(variants.values())}
                cache[key]={name:choices[b] for name,b in variants.items()}
                for tag in ("H249","H257"):
                    for mask,prefix in (("0000",""),("1111","mirror/")):
                        require(cache[key][tag+"/"+mask]==previous["cache"][key][prefix+tag+"/group/unique"],
                                "endpoint control changed")
        tables[study]=m.summary(m.assess(rows,trials,cache,model["outputs"]),variants)
        print(study,len(cache),flush=True)
    require(cache.keys()==previous["cache"].keys(),"missing images")
    return dict(prior=m.SHA(path),code=m.SHA(Path(__file__)),settings=variants,summary=tables,cache=cache)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    base=cli.parse_args().archive.resolve()
    out=base/"H266/groups.json"
    require(not out.exists(),"preserve prior result")
    journal.store(out,calculate(base))
    print(m.SHA(out))
