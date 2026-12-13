"""H235. Diagnose unique first predictions without changing or driving the network."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import anticipation_audit as ref, located_trace as spatial, quiet_study, terminal_audit as k
from .audit import require
from .field_audit import Persistent
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster


def interval(known,excite,target):
    """Inclusive endpoints. A silent channel is ineligible even at large tolerances."""
    require(isinstance(known,int) and 0<=target<len(excite) and all(0<=v<=known for v in excite),"counts")
    if not excite[target]:
        return None
    low = known-excite[target]
    others = [known-v for j,v in enumerate(excite) if j!=target and v]
    if not others:
        return [low,None]
    return [low,min(others)-1] if low<min(others) else None


def scope(grid,codes):
    """Locate every instance. Only codes entirely confined to the text band count as exclusive."""
    if not codes:
        return dict(total=0,occurrences=0,exclusive=0,columns=[])
    y,x = np.nonzero(np.isin(grid,np.array(list(codes),dtype=np.uint64),kind="sort"))
    require(set(grid[y,x].tolist())==codes,"missing pattern")
    # Windows are 8x8, top-left corner (x,y). Band rows 80..134 inclusive.
    outside = (y<80)|(y+7>134)
    exclusive = codes-set(grid[y[outside],x[outside]].tolist())
    groups = []
    for left in np.unique(x).tolist():
        if not groups or left>groups[-1][1]+1:
            groups.append([left,left+7])
        else:
            groups[-1][1] = left+7
    return dict(total=len(codes),occurrences=len(x),exclusive=len(exclusive),columns=groups)


def observe(folder,rows,layer,start):
    local = Persistent(start)
    require([r["slot"] for r in rows]==list(range(10)),"prefix order")
    for r in rows:
        net = r["net"]
        grid = spatial.fields(raster(folder,r))
        projected,step = local.advance(grid,bool(net["local"]["active"]),bool(r["executed"]))
        require(step==net["trace"],"different projected state")
        local.trace.quiet = net["quiet"]["connected"]
    value = net["prediction"]
    inputs = spatial.pool(projected)
    output = ref.lab.predict(layer,inputs,"tolerant",net["local"]["fired"])
    require(all(v==value[key] for key,v in output.items()) and not net["successor"]["fired"]
            and not net["local"]["fired"],"different or mixed input")
    known = {c for c in inputs if layer.seen[c]>=2}
    counts = output["excite"]
    limits = {}
    for key in ("l","p"):
        i = k.PORTS.index(key)
        codes = {c for pos,c in known if layer.coactive[i][pos,c]<2}
        require(len(codes)==output["familiar"]-counts[i],"missing code count")
        limits[key] = scope(projected,codes)
    target = k.COMMANDS[r["task"]%2][0]
    return dict(trial=r["trial"],previous=rows[0]["task"],task=r["task"],target=target,
                sensor=r["sensor"],familiar=len(known),excite=counts,
                fired=[k.PORTS[i] for i in output["fired"]],sent=r["sent"],
                interval=interval(len(known),counts,k.PORTS.index(target)),missing=limits)


def summary(cases):
    """Coverage is constant between successive interval endpoints."""
    events = {0,8}
    for c in cases:
        if c["interval"] is not None:
            lo,hi = c["interval"]
            events.add(lo)
            if hi is not None:
                events.add(hi+1)
    def covers(t,limits):
        return limits is not None and limits[0]<=t and (limits[1] is None or t<=limits[1])
    counts = {t:sum(covers(t,c["interval"]) for c in cases) for t in sorted(events)}
    require(all(covers(8,c["interval"])==(c["fired"]==[c["target"]]) for c in cases),"observed tolerance")
    return dict(size=len(cases),possible=sum(c["interval"] is not None for c in cases),
                observed=counts[8],maximum=max(counts.values()),changes=counts)


def measure(parent):
    prior = parent/"H220"
    learned = quiet_study.course(prior)
    layer = ref.course_state(prior,learned)
    result = {}
    for tag,n in (("H231",8),("H234",16)):
        root = parent/tag
        runs,audit,rows = archive(root,"tests")
        require(len(runs)==n and len(rows)==n*17==audit["windows"] and
                journal.fingerprint(root/"course.nvm")==journal.fingerprint(parent/"H231/course.nvm"),
                "different protocol")
        _,gray,_ = ref.live_contacts.history(root/"course.nvm",quiet_study.END)
        start = spatial.fields(gray)
        cases = [observe(root/"tests",rows[17*i:17*i+10],layer,start) for i in range(n)]
        result[tag] = dict(cases=cases,summary=summary(cases),
                           audit=journal.fingerprint(root/"tests/audit.json"))
        print(tag,result[tag]["summary"],flush=True)
    return dict(protocol="H235",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H235.md")),studies=result)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    parent,path=args.archive.resolve(),args.output.resolve()
    require(not args.output.is_symlink() and path.parent==parent/"setup-H235" and not path.exists(),
            "private output")
    memory_limit(100_000_000)
    path.parent.mkdir(exist_ok=True)
    data=measure(parent)
    with path.open("x") as f:
        f.write(journal.compact(data))
    print(journal.fingerprint(path))
