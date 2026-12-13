"""H228. Compare two real first-keystroke effects on position-specific fields."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import field_audit as test, located_trace as spatial, retained_codes as old
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster


def displacement(a,b,c,d):
    """Infer translation from two raw changes. Never align a network input."""
    left,right = [np.argwhere(x!=y) for x,y in ((a,b),(c,d))]
    if not len(left) or not len(right):
        return None
    diff = left[0]-right[0]
    aligned = np.array_equal(left,right+diff)
    return dict(y=int(diff[0]),x=int(diff[1]),left=len(left),right=len(right),aligned=aligned,
                before=aligned and np.array_equal(a[tuple(left.T)],c[tuple(right.T)]),
                after=aligned and np.array_equal(b[tuple(left.T)],d[tuple(right.T)]))


def assess(memory,start,actual,reference):
    previous = spatial.pool(start)
    x,y = spatial.pool(actual),spatial.pool(reference)
    extra,missing = x-y,y-x
    common = x&y
    retained = spatial.pool(start[start==actual]) & extra
    added = spatial.pool(actual[start!=actual]) & extra
    require(retained|added==extra and retained<=previous, "exclusive origins")
    read = {k:old.discharge(memory,codes) for k,codes in
            (("field",x),("reset",y),("intersection",common),("union",x|y))}
    def inhibitory(keys,i):
        return len((keys & memory[0])-memory[1][i])
    effects = []
    for i in read["reset"]["fired"]:
        parts = {k:inhibitory(codes,i) for k,codes in
                 (("common",common),("extra",extra),("missing",missing),
                  ("retained_only",retained-added),("added_only",added-retained),("mixed",retained&added))}
        require(parts["common"]+parts["extra"]==read["field"]["inhibit"][i] and
                parts["common"]+parts["missing"]==read["reset"]["inhibit"][i] and
                parts["retained_only"]+parts["added_only"]+parts["mixed"]==parts["extra"],
                "inhibitory decomposition")
        effects.append(dict(port=old.PORTS[i],excitation=read["field"]["excite"][i],**parts))
    return dict(extra=len(extra),missing=len(missing),retained=len(retained),added=len(added),
                both=len(retained&added),read=read,effects=effects)


def measure(parent):
    field,reset = parent/"H227",parent/"H223"
    _,audit,rows = archive(field,"tests")
    _,previous,baseline = archive(reset,"tests")
    require(audit["reference"]==journal.fingerprint(reset/"tests/audit.json")
            and audit["source"]==journal.fingerprint(Path(test.__file__)) and
            audit["matched_h223"]==72 and previous["matched_h220"]==144 and
            len(rows)==136 and len(baseline)==272,"unverified comparison")
    prior = parent/"H220"
    memory = old.confirmed(*old.quiet_release.memory(prior))
    _,gray,_ = test.old.live_contacts.history(field/"course.nvm",test.lab.START)
    grid = spatial.fields(gray)
    out = []
    for j in range(8):
        seq = rows[j*17:j*17+11]
        other = baseline[(8+j)*17+9:(8+j)*17+11]
        a,b = seq[9:]
        c,d = other
        require(a["task"]==b["task"]==c["task"]==d["task"]==18+j and a["arm"]=="keep"
                and c["arm"]=="reset" and a["sent"]==b["executed"] and c["sent"]==d["executed"]
                and a["after"]==b["image"] and c["after"]==d["image"],"timing")
        ref,after = (spatial.fields(raster(reset/"tests",r)) for r in other)
        net = test.Persistent(grid)
        for i,r in enumerate(seq):
            raw = spatial.fields(raster(field/"tests",r))
            projected,s = net.advance(raw,bool(r["net"]["local"]["active"]),bool(r["executed"]))
            require(s==r["net"]["trace"],"different trace")
            net.trace.quiet = r["net"]["quiet"]["connected"]
            if i==9:
                initial,visible = projected,raw
        same = bool(a["sent"]) and a["sent"]==c["sent"]
        entry = dict(task=18+j,key=a["sent"],other=c["sent"],matched=same,
                     before_equal=np.array_equal(initial,ref))
        if same:
            entry.update(raw=displacement(visible,raw,ref,after),
                         **assess(memory,initial,projected,after))
            for key,source in (("field",b),("reset",d)):
                require(all(entry["read"][key][k]==source["net"]["prediction"][k] for k in
                            ("fired","active","familiar","excite")), "neural readout")
            print(entry["task"],entry["key"],entry["raw"],entry["extra"],entry["missing"],
                  [v["keys"] for v in entry["read"].values()],entry["effects"],flush=True)
        out.append(entry)
    return dict(protocol="H228",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H228.md")),
                h227=journal.fingerprint(field/"tests/audit.json"),h223=audit["reference"],trials=out)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    parent,output=args.archive.resolve(),args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and output.parent==parent/"setup-H228","private output")
    memory_limit(100_000_000)
    result=measure(parent)
    output.parent.mkdir(exist_ok=True)
    with output.open("x") as f:
        f.write(journal.compact(result))
    print(journal.fingerprint(output))
