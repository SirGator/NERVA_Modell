"""H226. Confirm each overlapping field's original 8x8 value before pooling.

python -B -m intrinsic.located_trace "$INTR" "$INTR/setup-H226/results.json"
No alternate image is sent to the network. Only frozen afferent readouts are compared.
"""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import sensory_trace as previous, retained_codes as old
from .audit import require
from .hundred_controls import memory_limit
from .local_pattern import patterns


def fields(gray):
    """Bit x+8*y denotes a dark pixel relative to this field's top-left corner."""
    height,width = gray.shape
    require(min(gray.shape)>=8, "eight-pixel field")
    rows = np.zeros((height,width-7),np.uint8)
    for x in range(8):
        rows |= (gray[:,x:x+width-7]<=71).astype(np.uint8)<<x
    values = np.zeros((height-7,width-7),np.uint64)
    for y in range(8):
        values |= rows[y:y+height-7].astype(np.uint64)<<(8*y)
    return values


def pool(values):
    return frozenset((0,c) for c in np.unique(values).tolist())


class Located:
    """-1 means unmarked. A marked field can retain any of the 64-bit patterns."""
    def __init__(self):
        self.last = None
        self.quiet = False

    def transition(self, values, optical, copy):
        if self.last is None:
            self.last = values
            self.original = values.copy()
            self.count = np.full(values.shape,-1,dtype=np.int8)
        require(values.shape==self.last.shape and values.dtype==np.uint64,"field layout")
        changed = values!=self.last
        eligible = self.quiet and not copy
        stable,unexpected = eligible and not optical, eligible and optical
        ready = (self.count==2) & ~changed & unexpected
        projected = np.where(ready,self.original,values)
        # Repeated changes with a copy preserve the first value, even A -> B -> C.
        if copy:
            fresh = changed & (self.count<0)
            self.original[fresh] = self.last[fresh]
            self.count[changed] = 0
            self.count[changed & (self.original==values)] = -1
        else:
            self.count[changed] = -1
        unfinished = (self.count>=0) & (self.count<2) & ~changed
        if stable:
            self.count[unfinished] += 1
        else:
            self.count[unfinished] = 0
        self.last = values
        return projected,dict(changed=int(changed.sum()),marked=int((self.count>=0).sum()),
                              mature=int((self.count==2).sum()),projected=int(ready.sum()),
                              stable=stable,unexpected=unexpected)


def locations(grid, code):
    """All (x,y) field origins. Descriptive only, after both projections."""
    return np.argwhere(grid==code)[:,::-1].tolist()


def differences(grids, restored, expected, pooled, memory, target):
    """Trace every H225 mismatch, including multi-location collisions."""
    seen,contacts = memory
    out = []
    for key in sorted(pool(expected)^pooled):
        code = key[1]
        sites = [locations(v,code) for v in grids]
        out.append(dict(code=str(code),hex=f"{code:016x}",sites=sites,
                        projected=locations(restored,code),reference=locations(expected,code),
                        h225_present=key in pooled, familiar=key in seen,
                        target_inhibit=key in seen and key not in contacts[old.PORTS.index(target)],
                        target_excite=key in contacts[old.PORTS.index(target)],
                        quiet_excite=key in contacts[-2]))
    return out


def measure(parent):
    root,prior = parent/"H223",parent/"H220"
    path = parent/"setup-H225/results.json"
    baseline = old.read(path)
    _,audit,rows = old.archive(root,"tests")
    study = previous.follow_study.verify(root)
    require(audit["windows"]==len(rows)==272 and audit["matched_h220"]==144
            and baseline["protocol"]=="H225" and len(baseline["trials"])==16
            and baseline["h223"]==journal.fingerprint(root/"tests/audit.json")
            and baseline["course"]==study["parent"]["sha256"]
            and baseline["source"]==journal.fingerprint(Path(previous.__file__))
            and baseline["readout"]==journal.fingerprint(Path(old.__file__)), "H225 source or history")
    memory = old.confirmed(*old.quiet_release.memory(prior))
    cache = {}

    def inputs(row):
        key = row["sensor"]
        if key not in cache:
            gray = old.raster(root/"tests",row)
            grid = fields(gray)
            codes = pool(grid)
            require(codes==frozenset(old.anticipate.features(gray,"pooled")), "pattern bit order")
            cache[key] = gray,grid,codes
        return cache[key]

    trials = []
    for arm,part,trial,first,second in previous.follow_study.schedule():
        seq = rows[trial*17:trial*17+10]
        trace,control = Located(),previous.Traces()
        record = baseline["trials"][trial]
        require((record["arm"],record["trial"],record["task"])==(arm,trial,second),"trial identity")
        history,grids = [],[]
        before = None
        for j,r in enumerate(seq):
            require((r["trial"],r["arm"],r["slot"],r["task"],r["executed"])==
                    (trial,arm,j,first if j<9 else second,seq[j-1]["sent"] if j else []),"order or copy")
            gray,grid,codes = inputs(r)
            grids.append(grid)
            active = r["net"]["local"]["active"]
            if j:
                require(patterns(before,gray)==active,"optical event")
            before = gray
            real = old.discharge(memory,codes)
            q = real["quiet"]["fired"][0]
            require(q==r["net"]["quiet"]["connected"] and
                    all(real[k]==r["net"]["prediction"][k] for k in ("active","familiar","excite","fired")),
                    "stored response")
            optical,copy = bool(active),bool(r["executed"])
            projected,step = trace.transition(grid,optical,copy)
            ready,prior_step = control.transition(codes,optical,copy)
            require(prior_step==record["history"][j],"H225 counter mismatch")
            if j<9:
                require(not step["projected"] and np.array_equal(grid,projected),"earlier projection")
            history.append(step)
            trace.quiet = control.quiet = q

        # No access to the reset reference or the target before this point.
        other = rows[17*(part+8)+9]
        require(other["arm"]=="reset" and other["task"]==second,"reference task")
        _,expected,reference = inputs(other)
        target = old.COMMANDS[second%2][0]
        pooled = previous.projections(codes,ready)["both"]
        h225 = previous.readout(memory,pooled,reference,target)
        require(h225==record["responses"]["both"] and
                record["reference"]==previous.readout(memory,reference,reference,target),"H225 reconstruction")
        restored = pool(projected)
        a,b = old.discharge(memory,restored),old.discharge(memory,reference)
        response = previous.readout(memory,restored,reference,target)
        collision = differences(grids,projected,expected,pooled,memory,target)
        entry = dict(arm=arm,task=second,trial=trial,target=target,history=history,
                     field_count=grid.size,marked=history[8]["marked"],mature=history[8]["mature"],
                     projected=history[9]["projected"],different=int((projected!=expected).sum()),
                     identical=restored==reference,agree=a["fired"]==b["fired"] and
                     a["quiet"]["fired"]==b["quiet"]["fired"],equal_readout=a==b,
                     h225=h225,response=response,reference=record["reference"],
                     active=a["fired"],quiet=a["quiet"]["fired"],collisions=collision)
        trials.append(entry)
        print(arm,second,entry["marked"],entry["projected"],entry["different"],entry["identical"],
              entry["agree"],len(collision),flush=True)

    def totals(group):
        return dict(n=len(group),marked=sum(r["marked"] for r in group),
                    equal_fields=sum(not r["different"] for r in group),
                    correct=sum(r["response"]["correct"] for r in group),
                    **{k:sum(r[k] for r in group) for k in ("identical","agree","equal_readout")})
    return dict(protocol="H226",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H226.md")),
                h225=journal.fingerprint(path),h223=baseline["h223"],course=baseline["course"],
                trials=trials,totals={a:totals([r for r in trials if r["arm"]==a])
                                      for a in previous.follow_study.TEST})


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    parent,output=args.archive.resolve(),args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and output.parent==parent/"setup-H226","private output")
    memory_limit(100_000_000)
    result=measure(parent)
    output.parent.mkdir(exist_ok=True)
    with output.open("x") as f:
        f.write(journal.compact(result))
    print(result["totals"],journal.fingerprint(output))
