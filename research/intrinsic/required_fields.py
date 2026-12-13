"""H241. Offline comparison of two local conditions on the same recorded inputs."""
import argparse
from collections import Counter
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import anticipate, folder_build as lab, folder_probe as probe, terminal_audit as k
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster

REST=len(k.PORTS)
NAMES=(*k.PORTS,"quiet")


class Required:
    """One trace per visible response. Update the intersection even after saturation."""
    def __init__(self):
        self.count=Counter()
        self.shared={}
        self.seen=Counter()
        self.pairs={}

    def observe(self,before,responses):
        self.seen.update(before)
        for i in set(responses):
            self.pairs.setdefault(i,Counter()).update(before)
            self.shared.setdefault(i,set(before)).intersection_update(before)
            self.count[i]=min(2,self.count[i]+1)

    def evaluate(self,codes):
        known={x for x in codes if self.seen[x]>=2}
        old=[i for i in sorted(self.pairs) if known and all(self.pairs[i][x]>=2 for x in known)]
        missing={NAMES[i]:len(self.shared[i]-codes) for i in old}
        new=[i for i in old if self.count[i]==2 and not missing[NAMES[i]]]
        return dict(old=[NAMES[i] for i in old],new=[NAMES[i] for i in new],missing=missing)


def teach(rows,folder):
    full,partial=Required(),Required()
    previous=None
    for j,r in enumerate(rows):
        net=r["net"]
        if previous is not None:
            outputs=net["source"]["prediction"]["optical"]+([] if net["local"]["active"] else [REST])
            full.observe(previous,outputs)
            # Select the two recorded repetitions of the first four examples
            # after reconstructing the continuous stream. Never stitch new pairs.
            if (j-1)%24<12:
                partial.observe(previous,outputs)
        previous=set(anticipate.features(raster(folder,r),"pooled"))
    return full,partial


def measure(base):
    root=base/"H239"
    study=k.read(root/"study.json")
    report=k.read(root/"probe.json")
    require(report["study"]==journal.fingerprint(root/"study.json") and
            report["script"]==journal.fingerprint(Path(probe.__file__)) and
            study["setup"]==journal.fingerprint(root/"setup/meta.json") and
            study["course"]==journal.fingerprint(root/"course.json") and
            k.read(root/"course.json")["trace"]==journal.fingerprint(root/"course.jsonl"),"H239 checks")
    rows=k.h.lines(root/"course.jsonl")
    require(len(rows)==48,"course length")
    layer,partial=teach(rows,root/"train")
    cache={}
    def read(key,gray):
        if key not in cache:
            codes=set(anticipate.features(gray(),"pooled"))
            cache[key]=layer.evaluate(codes),partial.evaluate(codes)
        return cache[key]
    def check(v,expected):
        require(v["old"]==expected["fired"]+(["quiet"] if expected["stop"] else []),"baseline readout")
    retained=[]
    for e,p in zip(k.read(root/"setup/meta.json")["entries"],report["probes"],strict=True):
        require(e["name"]==p["name"],"calibration order")
        for field in ("initial","typed","listed","question","answer"):
            key=e[field]
            if key is not None:
                v,u=read(("original",key),lambda:probe.grid(root/"setup",key))
                check(v,p[field])
                retained.append(dict(name=e["name"],field=field,expected=p["expected"],partial=u,**v))
    labs={}
    for experiment in ("H237","H240"):
        folder=base/experiment/"tests"
        _,audit,records=archive(base/experiment,"tests")
        require(audit["windows"]==len(records)==272,"test length")
        active=[]
        for r in records:
            if experiment=="H237" and r["slot"]>=9:
                continue
            v,_=read(("sensor",r["sensor"]),lambda:raster(folder,r))
            if experiment=="H237":
                entry=report["controls"][len(active)]
                require(entry["i"]==r["i"],"control order")
                check(v,entry)
            else:
                source=r["net"]["source"]
                check(v,dict(fired=[k.PORTS[i] for i in source["prediction"]["fired"]],
                             stop=source["quiet"]["fired"][0]))
            active.append(dict(i=r["i"],arm=r["arm"],slot=r["slot"],**v))
        labs[experiment]=dict(audit=journal.fingerprint(folder/"audit.json"),rows=active)
    return dict(protocol="H241",plan=journal.fingerprint(Path(__file__).with_name("H241.md")),
                script=journal.fingerprint(Path(__file__)),probe=journal.fingerprint(root/"probe.json"),
                shared={NAMES[i]:len(s) for i,s in layer.shared.items()},calibration=retained,tests=labs)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    base=cli.parse_args().archive.resolve()
    memory_limit(100_000_000)
    folder=base/"setup-H241"
    folder.mkdir(exist_ok=True)
    data=measure(base)
    with (folder/"results.json").open("x") as f:
        print(journal.compact(data),file=f)
    print(data["shared"],journal.fingerprint(folder/"results.json"))
