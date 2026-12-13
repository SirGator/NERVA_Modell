"""H216. Local prediction of a visual response from the preceding desktop.

The training call receives just attenuated rasters. No task, key, phase,
mask, previous prediction or subsequent test outcome enters plasticity.
"""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from .effect_range import response
from .live_contacts import history
from .local_pattern import patterns
from .sequence_origin import archive, raster
from .terminal_audit import PORTS, COMMANDS

MODES = ("fixed","pooled")
PROFILES = (("next","dual",1),("strict",16,1),("same","dual",0))
END = 29232


def features(gray,mode):
    """Bit x+8*y is one at a dark pixel. Every active axon counted once."""
    h,w = gray.shape
    require(h%8 == w%8 == 0 and min(h,w)>=8 and mode in MODES, "field layout")
    dark = gray <= 71
    if mode == "fixed":
        bits = np.packbits(dark.reshape(h//8,8,w//8,8).transpose(0,2,1,3),
                           axis=3,bitorder="little")
        codes = np.ascontiguousarray(bits).reshape(-1,8).view("<u8").ravel().tolist()
        return [(i,x) for i,x in enumerate(codes)]
    lines = np.zeros((h,w-7),np.uint8)
    for i in range(8):
        lines |= dark[:,i:i+w-7].astype(np.uint8)<<i
    codes = np.zeros((h-7,w-7),np.uint64)
    for i in range(8):
        codes |= lines[i:i+h-7].astype(np.uint64)<<(8*i)
    return [(0,x) for x in np.unique(codes).tolist()]


class Anticipation:
    """A two-step saturating counter on each afferent and each local contact."""
    def __init__(self):
        self.seen = Counter()
        self.coactive = [Counter() for _ in PORTS]

    def learn(self, inputs, fired):
        require(len(fired)==len(set(fired)) and all(0<=p<len(PORTS) for p in fired), "firing ports")
        changes = [0,0,0,0]
        for j in inputs:
            if self.seen[j]<2:
                self.seen[j]+=1
                changes[0]+=1
                changes[1]+=int(self.seen[j]==2)
            for i in fired:
                row=self.coactive[i]
                if row[j]<2:
                    row[j]+=1
                    changes[2]+=1
                    changes[3]+=int(row[j]==2)
        return changes

    def discharge(self, inputs):
        known = [j for j in inputs if self.seen[j]>=2]
        n = len(known)
        excite = [sum(row[j]>=2 for j in known) for row in self.coactive]
        return dict(active=len(inputs), familiar=n, excite=excite,
                    fired=[p for p,v in enumerate(excite) if n and v==n])

    def snapshot(self):
        def items(c):
            return sorted((pos,code,v) for (pos,code),v in c.items())
        return dict(seen=items(self.seen),coactive=[items(row) for row in self.coactive])


def lesson(on, grids, mode, factor, lag):
    """Association learning has no access to the trial boundaries within grids."""
    net = Anticipation()
    prior = None
    trace = []
    for grid in grids:
        active = patterns(None if prior is None else prior["gray"],grid["gray"])
        fired = response(on,active,factor)
        selected = prior if lag else grid
        delta = net.learn(selected[mode],fired) if selected is not None else [0]*4
        trace.append(dict(fired=fired, changes=delta))
        prior = grid
    return net, trace


def evaluate(net, rows, images, exams, mode):
    # All labels are read here only after training.
    predictions = {key:net.discharge(k[mode]) for key,k in images.items()}
    sequences = []
    for j in range(0,len(rows),6):
        group = rows[j:j+6]
        expected = [r["external"] for r in group]
        observed = [[PORTS[p] for p in predictions[r["sensor"]]["fired"]] for r in group]
        sequences.append(dict(i=group[0]["i"], expected=expected, observed=observed,
                              exact=observed==expected))
    first = []
    for r in exams:
        fired = [PORTS[p] for p in predictions[r["sensor"]]["fired"]]
        target = COMMANDS[r["task"]%2][0]
        first.append(dict(i=r["i"],task=r["task"],target=target,fired=fired,exact=fired==[target]))
    return dict(predictions=predictions,sequences=sequences,first=first,
                exact=sum(e["exact"] for e in sequences),
                correct=sum(e["exact"] for e in first))


def stream(root, rows, exams, initial):
    images = {}
    for folder,samples in (("train",rows),("tests",exams)):
        for row in samples:
            if row["sensor"] not in images:
                grid = raster(root/folder,row)
                images[row["sensor"]] = dict(gray=grid,**{mode:features(grid,mode) for mode in MODES})
    views = [images[r["sensor"]] for r in rows]
    results = {}
    for mode in MODES:
        for name,factor,lag in PROFILES:
            net,trace = lesson(initial,views[:24],mode,factor,lag)
            mid = evaluate(net,rows,images,exams,mode)
            net,course = lesson(initial,views,mode,factor,lag)
            require(course[:24]==trace, "different prefix")
            end = evaluate(net,rows,images,exams,mode)
            key = mode+"_"+name
            results[key] = dict(mid=mid,end=end,course=course,
                                afferents=len(net.seen),contacts=sum(len(v) for v in net.coactive),
                                confirmed=sum(sum(n==2 for n in v.values()) for v in net.coactive))
            print(key,mid["exact"],end["exact"],end["correct"],[k["fired"] for k in end["first"]],
                  end["sequences"][0]["observed"],end["sequences"][1]["observed"],flush=True)
    return results


def measure(root):
    _,audit,train = archive(root,"train")
    _,checked,tests = archive(root,"tests")
    require(root.name=="H211" and len(train)==272 and len(tests)==408, "H211 inputs")
    results = {}
    for arm in ("clean","erase"):
        key = f"train/states/{arm}-1.nvm"
        origin = audit["endpoints"][key]
        require(origin["sha256"]==journal.fingerprint(root/key) and origin["tick"]==END
                and not origin["last_action"],"parent")
        model,_,_ = history(root/key,END)
        rows = [r for r in train if r["arm"]==arm and r["role"]=="observe"]
        exams = [r for r in tests if r["arm"]==arm+"8" and r["slot"]==0]
        require(len(rows)==48 and len(exams)==6 and all(not r["executed"] and
                not r["sent"] and r["slot"]==i%6 for i,r in enumerate(rows)), "passive observation")
        results[arm] = stream(root,rows,exams,model.on)
    return dict(protocol="H216",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H216.md")),
                training=audit["manifest_sha256"],tests=checked["manifest_sha256"],arms=results)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    root,output=args.archive.resolve(),args.output.resolve()
    require(not args.output.is_symlink() and not output.exists()
            and not output.is_relative_to(root),"preserve input")
    content=journal.compact(measure(root))
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("x") as f:
        f.write(content)
    print(journal.fingerprint(output))
