"""H179. Exact signed currents for arbitrarily many repetitions of recorded H176 pairs.

All polynomial calculations use Python integers. The physical assay still ends
at 288 inputs. Only the local update, with fixed inputs, is extrapolated.
"""
import argparse
from collections import defaultdict
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import panel_boundary as boundary, panel_predict as predict, terminal_audit as k
from .audit import require


def sign(x):
    return int(x > 0) - int(x < 0)


def value(p,t):
    a,b,c = p
    return (a*t+b)*t+c


def shifted(p,t):
    a,b,_ = p
    return a,2*a*t+b,value(p,t)


def tail(p):
    """Certificate for every integer t >= 0 in a translated final polynomial."""
    a,b,c = p
    if min(a,b,c) >= 0:
        return True
    if a <= 0 and b <= 0 and c < 0:
        return False
    return None


def pieces(p,lo,hi):
    """Partition a finite integer interval [lo,hi) using exact quadratic extrema."""
    if lo >= hi:
        return
    a,b,_ = p
    points = [lo,hi-1]
    if a:
        v = -b//(2*a)
        points.extend(t for t in (v,v+1) if lo <= t < hi)
    slow = [value(p,t) >= 0 for t in points]
    if all(slow) or not any(slow):
        yield lo,slow[0]
    else:
        mid = (lo+hi)//2
        yield from pieces(p,lo,mid)
        yield from pieces(p,mid,hi)


def contact_changes(y,m):
    """Changes of sign(y + k*m), keeping a possible integer zero as a separate sample."""
    if m == 0 or sign(y) == sign(m):
        return
    root = abs(y)//abs(m)
    for t in (root,root+1):
        if t > 0:
            delta = sign(y+t*m)-sign(y+(t-1)*m)
            if delta:
                yield t,delta


def trace(terms):
    # Each contact contributes (a*k²+b*k+c) sign(y+m*k).
    change = defaultdict(lambda:[0,0,0])
    change[0] = [0,0,0]
    last = 0
    for a,b,c,y,m in terms:
        if m and sign(y) != sign(m):
            last = max(last,abs(y)//abs(m)+1)
        for t,delta in ((0,sign(y)), *contact_changes(y,m)):
            for j,w in enumerate((a,b,c)):
                change[t][j] += delta*w
    poly = [0,0,0]
    runs = []
    cuts = sorted(change)
    def extend(t,state):
        if not runs or runs[-1][1] != state:
            runs.append([t,state])
    for i,lo in enumerate(cuts):
        poly = [x+y for x,y in zip(poly,change[lo],strict=True)]
        if lo == 0:
            initial = value(poly,0)
        if i+1 < len(cuts):
            hi = cuts[i+1]
        else:
            hi = max(last,lo)
            while tail(shifted(poly,hi)) is None:
                hi = max(1,hi*2)
        for t,state in pieces(poly,lo,hi):
            extend(t,state)
    proof = shifted(poly,hi)
    extend(hi,tail(proof))
    require(runs[0] == [0,initial >= 0] and hi >= last, "rate partition")
    return dict(initial=initial,runs=runs,cuts=len(cuts),stable_inputs=last,
                certificate=dict(start=hi,abc=list(proof)))


def terms(head,cycle,q,port):
    """Form coefficients at the head and the repeating pair of blocks."""
    n,m = int(head.n),int(cycle.n)
    z,w = int(head.sz[port]),int(cycle.sz[port])
    for vals in zip(head.sx,cycle.sx,head.sxz[port],cycle.sxz[port],q,strict=True):
        x,u,p,r,v = map(int,vals)
        yield m*r-u*w, n*r+m*p-x*w-u*z, n*p-x*z, n*v-x, m*v-u


def joint(records):
    """All maximal half-open intervals of cycle counts with the requested rates."""
    changes = defaultdict(list)
    for i,r in enumerate(records):
        for t,slow in r["runs"]:
            changes[t].append((i,slow == (r["task"]%2 == 0)))
    correct = [False]*len(records)
    spans = []
    for t in sorted(changes):
        for i,state in changes[t]:
            correct[i] = state
        if all(correct):
            if not spans or spans[-1][1] is not None:
                spans.append([t,None])
        elif spans and spans[-1][1] is None:
            spans[-1][1] = t
    return spans


def course(blocks,arm,parity):
    # Odd lengths start after the first block. Even lengths start after two.
    require(arm in boundary.ARMS and parity in (1,2), "schedule")
    steps = (arm,arm[::-1]) if parity == 1 else (arm[::-1],arm)
    first,second = (blocks[x] for x in steps)
    require(np.array_equal(first.end,second.x[0]) and np.array_equal(second.end,first.x[0])
            and np.array_equal(blocks[arm[:parity]].end,first.x[0]), "broken cycle")
    x = np.concatenate((first.x,second.x))
    z = np.concatenate((first.z,second.z))
    require(x.shape == (96,4096) and z.shape == (96,29) and x.dtype == z.dtype == np.int64
            and 0 <= x.min() <= x.max() <= 255 and 0 <= z.min() <= z.max() <= 1024, "block bounds")
    return boundary.Counts(len(x),x.sum(0),z.sum(0),z.T@x)


def measure(root):
    _,blocks,saved,repeats = boundary.archive(root)
    require(all(not r["sensor_changes"] and not r["inner_x"]["changed"] and
                not r["inner_z"]["changed"] for r in repeats.values()),"uncontrolled block difference")
    reference = predict.predict(root)
    queries = boundary.previews(root)
    rows,groups = [],[]
    for arm in boundary.ARMS:
        for parity in (1,2):
            name = arm[:parity]
            cycle = course(blocks,arm,parity)
            for base in (50,54,58):
                tests = []
                for i in range(base,base+4):
                    for cue in "pz":
                        port = k.PORTS.index(cue)
                        info = trace(terms(saved[name],cycle,queries[i-50],port))
                        require(info["initial"] == predict.lookup(reference,name,i)[port],"measured origin")
                        tests.append(dict(arm=arm,offset=parity,task=i,cue=cue,**info))
                rows.extend(tests)
                groups.append(dict(arm=arm,offset=parity,base=base,
                                   p=joint(tests[::2]),z=joint(tests[1::2]),both=joint(tests)))
    return dict(protocol="H179",source=journal.fingerprint(Path(__file__)),
                pairs=journal.fingerprint(Path(boundary.__file__)),reference=reference["source"],
                training=reference["training"],setup=journal.fingerprint(root/"setup/meta.json"),
                rows=rows,groups=groups)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve study")
    result = measure(args.archive.resolve())
    with args.output.open("x") as stream:
        stream.write(journal.compact(result))
    for group in result["groups"]:
        print(group)
