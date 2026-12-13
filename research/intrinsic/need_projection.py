"""H238. Compare raw, projected, pooled and recognized inputs for identical follow-up texts."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import anticipation_audit as ref, located_trace as spatial, quiet_study, terminal_audit as k
from .field_audit import Persistent
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster


def pathway(grid,layer):
    pooled = spatial.pool(grid)
    known = frozenset(c for c in pooled if layer.seen[c]>=2)
    value = ref.lab.predict(layer,pooled,"tolerant",[])
    return dict(pooled=pooled,known=known,value=value)


def compare(a,b):
    return dict(pooled=len(a["pooled"]^b["pooled"]),known=len(a["known"]^b["known"]),
                familiar=[v["value"]["familiar"] for v in (a,b)],
                excitation=sum(x!=y for x,y in zip(a["value"]["excite"],b["value"]["excite"],strict=True)),
                fired=[[k.PORTS[i] for i in v["value"]["fired"]] for v in (a,b)])


def one(folder,batch,layer,prior):
    require([r["slot"] for r in batch]==list(range(10)),"prefix")
    memory = Persistent(prior)
    for r in batch:
        net = r["net"]
        raw = spatial.fields(raster(folder,r))
        projected,state = memory.advance(raw,bool(net["local"]["active"]),bool(r["executed"]))
        require(state==net["trace"],"trace")
        memory.trace.quiet = net["quiet"]["connected"]
    route = pathway(projected,layer)
    require(all(net["prediction"][name]==v for name,v in route["value"].items() if name!="relay"),
            "spatial projection")
    return dict(raw=raw,projected=projected,mask=memory.on,route=route,direct=pathway(raw,layer),
                net=net,sent=r["sent"],source=r["sensor"],task=r["task"],first=batch[0]["task"])


def differences(a,b):
    delta = a!=b
    return dict(total=int(delta.sum()),panel=int(delta[:27].sum()),
                terminal=int(delta[257:321,223:1032].sum()))


def pair(a,b):
    require(a["task"]==b["task"] and (a["first"],b["first"])==(8,9),"different request")
    nets = [a["net"],b["net"]]
    return dict(task=a["task"],inputs=[a["source"],b["source"]],choices=[a["sent"],b["sent"]],
                raw=differences(a["raw"],b["raw"]),projected=differences(a["projected"],b["projected"]),
                mask=differences(a["mask"],b["mask"]),active=[int(v["mask"].sum()) for v in (a,b)],
                direct=compare(a["direct"],b["direct"]),actual=compare(a["route"],b["route"]),
                quiet=[n["quiet"]["connected"] for n in nets],
                other=[sorted(set(n["local"]["fired"]+n["successor"]["fired"])) for n in nets],
                different_motor_counts=sum(x!=y for x,y in zip(*(n["motor"] for n in nets),strict=True)),
                different_core_ticks=sum(x["signature"]!=y["signature"]
                                         for x,y in zip(*(n["bins"] for n in nets),strict=True)))


def measure(root):
    _,audit,rows = archive(root,"tests")
    prior = root.parent/"H220"
    learned = quiet_study.course(prior)
    layer = ref.course_state(prior,learned)
    require(audit["windows"]==len(rows)==272 and audit["matched_h231"]==144
            and journal.fingerprint(root/"course.nvm")==journal.fingerprint(root.parent/"H231/course.nvm"),
            "wrong observer or histories")
    _,gray,_ = ref.live_contacts.history(root/"course.nvm",quiet_study.END)
    start = spatial.fields(gray)
    pairs = []
    for i in range(8):
        result = pair(*(one(root/"tests",rows[17*j:17*j+10],layer,start) for j in (i,i+8)))
        require(result["task"]==34+i,"task")
        pairs.append(result)
        print(result["task"],result["raw"]["total"],result["projected"]["total"],
              result["direct"]["known"],result["actual"]["known"],result["choices"],flush=True)
    return dict(protocol="H238",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H238.md")),
                audit=journal.fingerprint(root/"tests/audit.json"),pairs=pairs)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    root,path=args.archive.resolve(),args.output.resolve()
    require(root.name=="H237" and path.parent==root.parent/"setup-H238" and not args.output.is_symlink()
            and not path.exists(),"private output")
    memory_limit(100_000_000)
    path.parent.mkdir(exist_ok=True)
    result=measure(root)
    with path.open("x") as f:
        f.write(journal.compact(result))
    print(journal.fingerprint(path))
