"""H175. Move only the desktop panel in recorded H174 previews, without acting on the VM."""
import argparse
from hashlib import sha256
from math import isqrt
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import correction_study as lab, ordered_fields as fields, terminal_audit as k
from .audit import require
from .contact_response import anchors
from .learning_lag import coefficient
from .letter_optics import sensor
from .long_audit import checked_lines
from .order_replay import memory

HEIGHT = 26
WIDTH = 1280
DIST = fields.DISTANCES
D96 = slice(256*(len(DIST)+DIST.index(96)),256*(len(DIST)+DIST.index(96)+1))
# Counts at or above 4096 all give 255 after clipping.
TABLE = np.array([min(255,isqrt(16*i)) for i in range(4097)],dtype=np.int64)


def head(grid,height):
    """Count only pairs anchored in the first height rows, including the boundary."""
    require(0 < height and height+max(DIST) < grid.shape[0] and grid.shape[1] > max(DIST), "geometry")
    codes = anchors(grid[:height+max(DIST)+1])
    first = codes[:height]<<4
    hist = np.empty((2,len(DIST),256),dtype=np.int64)
    for i,d in enumerate(DIST):
        hist[0,i] = np.bincount((first[:,:-d] | codes[:height,d:]).ravel(),minlength=256)
        hist[1,i] = np.bincount((first | codes[d:height+d]).ravel(),minlength=256)
    return hist.ravel()


def sweep(grid,height):
    """Cyclic shift of pixels, never of 2x2 codes. Pair counting has no wrap-around."""
    width = grid.shape[1]
    fixed = fields.counts(grid)-head(grid,height)
    require(fixed.min() >= 0, "negative fixed count")
    q = np.empty((width,4096),dtype=np.int64)
    shifted = grid.copy()
    for offset in range(width):
        shifted[:height] = np.roll(grid[:height],offset,axis=1)
        hist = fixed+head(shifted,height)
        q[offset] = TABLE[np.minimum(hist,4096)]
        if offset in (0,1,width//2,width-1):
            full = fields.counts(shifted)
            require(np.array_equal(hist,full) and np.array_equal(q[offset],fields.encode(full)),
                    "full histogram check")
    return q


def components(d,q,linear):
    require(d.n in (192,240) and 0 <= q.min() <= q.max() <= 255 and
            0 <= d.sx.min() <= d.sx.max() <= d.n*255 and
            0 <= d.sz.min() <= d.sz.max() <= d.n*1024 and
            0 <= d.sxz.min() <= d.sxz.max() <= d.n*255*1024 and
            4096*d.n**3*255**2*1024 < 2**63, "current bounds")
    y = d.n*q-d.sx
    if not linear:
        y = np.sign(y)
    c = coefficient(d)
    currents = y[0]@c.T
    sub = c[[k.PORTS.index(key) for key in "pz"]].T
    both = y@sub
    down = y[:,D96]@sub[D96]
    return currents,down.T,(both-down).T


def contrast(d,r):
    require(len(d) == len(r) and len(d) > 0, "shift coverage")
    a,b = np.array(d,dtype=np.int64),np.array(r,dtype=np.int64)
    total = a+b
    slow = total[0] >= 0
    cross = (total >= 0) != slow
    only_d = (a+b[0] >= 0) != slow
    only_r = (b+a[0] >= 0) != slow
    changes = np.flatnonzero(cross)
    return dict(current=int(total[0]),low=int(total.min()),high=int(total.max()),
                first=int(changes[0]) if len(changes) else None,
                changes=int(cross.sum()),d_alone=int(only_d.sum()),rest_alone=int(only_r.sum()),
                both_needed=int((cross & ~only_d & ~only_r).sum()),
                cancelled=int((~cross & (only_d | only_r)).sum()))


def separation(copies,waits):
    # Every row is an assignment. The columns vary only the desktop panel.
    a,b = np.asarray(copies),np.asarray(waits)
    require(a.ndim == b.ndim == 2 and a.shape == b.shape and a.size, "contrast coverage")
    ca,wb = a.min(axis=0),b.max(axis=0)
    good = (ca >= 0) & (wb < 0)
    return dict(min_copy=int(ca.min()),max_wait=int(wb.max()),original=bool(good[0]),
                zero_offsets=int(good.sum()),ordered_offsets=int((ca > wb).sum()),
                stable_zero=bool(good.all()),threshold=bool(ca.min() > wb.max()))


def summarize(rows):
    by_key = {(r["arm"],r["cue"],r["task"]):r for r in rows}
    require(len(by_key) == len(rows) == 96, "conditions")
    results = {}
    for arm in lab.ARMS:
        group = [r for r in rows if r["arm"] == arm]
        counts = {key:sum(bool(r[key]) for r in group) for key in
                  ("changes","d_alone","rest_alone","both_needed","cancelled")}
        quartets,pairs = [],[]
        for cue in "pz":
            for base in (34,38,42):
                batch = [by_key[arm,cue,t] for t in range(base,base+4)]
                v = np.stack([np.add(r["d96"],r["rest"]) for r in batch])
                quartets.append(dict(cue=cue,base=base,**separation(v[::2],v[1::2])))
                for i in (0,2):
                    pairs.append(dict(cue=cue,base=base+i,**separation(v[i:i+1],v[i+1:i+2])))
        results[arm] = dict(counts=counts,quartets=quartets,pairs=pairs)
        print(arm,counts,flush=True)
    return results


def measure(root):
    study = lab.verify(root)
    prepared,_ = lab.setup(root)
    train = k.read(root/"train/audit.json")
    require(train["replayed"] and train["manifest_sha256"] == journal.fingerprint(root/"train/meta.json"),
            "course audit")
    models = {}
    for arm in lab.ARMS:
        old,before,_,binary = lab.origin(root,study,"tests",arm)
        require(train["endpoints"][old]["sha256"] == before == journal.fingerprint(root/old), "course")
        models[arm] = memory(root/old),binary == "hold"
    rows = []
    for entry in prepared["entries"]:
        raw = k.pixels(root/"setup",entry["image"]).translate(k.ATTENUATE)
        grid = np.frombuffer(raw,np.uint8).reshape(800,WIDTH,3).sum(2,dtype=np.int16)
        q = sweep(grid,HEIGHT)
        for arm,(d,linear) in models.items():
            current,down,rest = components(d,q,linear)
            for cue,a,b in zip("pz",down,rest,strict=True):
                require(current[k.PORTS.index(cue)] == a[0]+b[0], "partition")
                rows.append(dict(arm=arm,task=entry["index"],cue=cue,preview=sha256(raw).hexdigest(),
                                 original=current.tolist(),d96=a.tolist(),rest=b.tolist(),**contrast(a,b)))
        print("checked",entry["index"],flush=True)
    return dict(protocol="H175",source=journal.fingerprint(Path(__file__)),
                study=journal.fingerprint(root/"study.json"),training=journal.fingerprint(root/"train/audit.json"),
                height=HEIGHT,width=WIDTH,rows=rows,summary=summarize(rows))


def validate(root,output):
    result = k.read(output)
    folder = root/"tests"
    meta,audit = (k.read(folder/f) for f in ("meta.json","audit.json"))
    require(result["protocol"] == "H175" and result["source"] == journal.fingerprint(Path(__file__))
            and result["study"] == meta["study"] == journal.fingerprint(root/"study.json")
            and result["training"] == journal.fingerprint(root/"train/audit.json")
            and audit["protocol"] == "H174" and audit["replayed"] and
            audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "receipts")
    seq = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(seq) == 576 and summarize(result["rows"]) == result["summary"], "coverage")
    by_key = {(r["arm"],r["cue"],r["task"]):r for r in result["rows"]}
    for i,c in enumerate(lab.schedule()):
        v = by_key.pop((c.arm,c.cue,c.task))
        preview = sensor(folder,seq[6*i])
        require(sha256(preview.tobytes()).hexdigest() == v["preview"]
                and seq[6*i+1]["net"]["dendritic"]["current"] == v["original"]
                and v["current"] == v["original"][k.PORTS.index(c.cue)]
                and len(v["d96"]) == WIDTH and dict(v,**contrast(v["d96"],v["rest"])) == v,
                "measured preview or local current")
    require(not by_key, "missing tests")
    print("verified 96 previews and 2784 currents",journal.fingerprint(output))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--validate",action="store_true")
    args = cli.parse_args()
    require(not args.output.resolve().is_relative_to(args.archive.resolve()), "preserve recording")
    if args.validate:
        validate(args.archive.resolve(),args.output)
    else:
        require(not args.output.exists(), "preserve measurement")
        with args.output.open("x") as stream:
            stream.write(journal.compact(measure(args.archive.resolve())))
