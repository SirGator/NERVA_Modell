"""H180. Count all nonempty binary courses through 64 blocks of recorded pairs."""
import argparse
from collections import defaultdict
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import panel_boundary as b, panel_predict as predictor, terminal_audit as k

MAX_BLOCKS = 64
EDGES = ("AA","AB","BA","BB")
NAMES = ("A","B",*EDGES)
LIMIT = 192+48*MAX_BLOCKS
# For fixed Y signs, each of the two separate sums is bounded by the
# absolute maximum below. The subtraction is also safe in signed int64.
require(2 * 4096 * LIMIT**2 * 255 * 1024 < 2**63,"signed evaluation bound")


def extend(previous):
    """Keep the multiplicity and one deterministic witness per start and transition histogram."""
    following = {}
    for (first,last,*edges),(count,example) in previous.items():
        for letter in "AB":
            updated = edges.copy()
            updated[EDGES.index(last+letter)] += 1
            key = (first,letter,*updated)
            n,witness = following.get(key,(0,example+letter))
            following[key] = n+count,witness
    return following


def orders(limit):
    require(1 <= limit <= MAX_BLOCKS,"course size")
    table = {(s,s,0,0,0,0):(1,s) for s in "AB"}
    for size in range(1,limit+1):
        require(sum(n for n,_ in table.values()) == 2**size,"missing histories")
        yield size,table
        if size < limit:
            table = extend(table)


def grouped(table):
    # Same counts of A and B plus the same end give the same total delayed
    # input. Verify that fact against the actual arrays before sharing signs.
    groups = defaultdict(list)
    for (first,last,aa,ab,ba,bb),(count,word) in table.items():
        require(ab-ba == int(last == "B")-int(first == "B"),"transition balance")
        na = int(first == "A")+aa+ba
        w = (int(first == "A"),int(first == "B"),aa,ab,ba,bb)
        groups[na,last].append((w,count,word))
    return groups.values()


def basis(prior,blocks):
    ports = [k.PORTS.index(c) for c in "pz"]
    all_sums = [prior]
    for key in NAMES:
        segment = blocks[key]
        x,z = segment.x,segment.z
        require(x.shape == (48,4096) and z.shape == (48,29) and x.dtype == z.dtype == np.int64
                and 0 <= x.min() <= x.max() <= 255 and 0 <= z.min() <= z.max() <= 1024,
                "segment bounds")
        if len(key) == 2:
            require(np.array_equal(segment.x[0],blocks[key[0]].end) and
                    np.array_equal(segment.end,blocks[key[1]].end) and
                    np.array_equal(segment.x[1:],blocks[key[1]].x[1:]) and
                    np.array_equal(segment.z[1:],blocks[key[1]].z[1:]),"unstable transition")
        all_sums.append(b.Counts(48,x.sum(0),z.sum(0),z.T@x))
    require(prior.n == 192 and np.array_equal(blocks["A"].x[0],blocks["B"].x[0]),"initial view")
    for d in all_sums:
        for a,bound in ((d.sx,255),(d.sz,1024),(d.sxz,255*1024)):
            require(a.dtype == np.int64 and 0 <= a.min() <= a.max() <= d.n*bound,"counter bounds")
    return (np.stack([d.sx for d in all_sums]),np.stack([d.sz[ports] for d in all_sums]),
            np.stack([d.sxz[ports] for d in all_sums]))


def currents(parts,weights,q,n):
    x,z,xz = parts
    totals = weights @ x
    require(np.all(totals == totals[0]),"delay differs inside group")
    signs = np.sign(n*q-totals[0])
    # Sum C*sign(Y) by distributivity. Multiplicities of the courses
    # themselves never enter this matrix and are unbounded Python integers.
    signed_products = (xz @ signs.T).reshape(len(x),-1)
    left = n*(weights @ signed_products).reshape(len(weights),2,len(q))
    right = (weights @ z)[:,:,None]*(signs @ totals[0])
    return left-right


def evaluate(size,table,parts,q,reference):
    counts = [[0]*(m+1) for m in (8,8,8,24)]
    best = [None]*4
    for group in grouped(table):
        w = np.array([(1,*record[0]) for record in group],dtype=np.int64)
        require(np.all(w >= 0) and np.all(w.sum(1) == size+1),"block weights")
        data = currents(parts,w,q,192+48*size)
        if size <= 2:
            for (_,_,word),values in zip(group,data,strict=True):
                expected = [[predictor.lookup(reference,word,i)[k.PORTS.index(c)] for i in b.TASKS]
                            for c in b.CUES]
                require(values.tolist() == expected,"H176 current")
        good = ((data >= 0) == (np.arange(12)%2 == 0)).reshape(len(group),2,3,4)
        scores = good.sum((1,3))
        for j,(_,count,word) in enumerate(group):
            for i,hits in enumerate([*scores[j].tolist(),int(scores[j].sum())]):
                counts[i][hits] += count
                if best[i] is None or hits > best[i]["hits"]:
                    best[i] = dict(hits=hits,example=word,currents=data[j].tolist())
    require(all(sum(row) == 2**size for row in counts),"score distribution")
    return dict(blocks=size,histories=2**size,classes=len(table),scores=counts,best=best)


def measure(root):
    prior,blocks,_,_ = b.archive(root)
    parts = basis(prior,blocks)
    q = b.previews(root)
    require(q.dtype == np.int64 and q.shape == (12,4096) and 0 <= q.min() <= q.max() <= 255,"queries")
    ref = predictor.predict(root)
    results = []
    for size,table in orders(MAX_BLOCKS):
        row = evaluate(size,table,parts,q,ref)
        results.append(row)
        print(size,row["classes"],[v["hits"] for v in row["best"]],[x[-1] for x in row["scores"]],flush=True)
    return dict(protocol="H180",source=journal.fingerprint(Path(__file__)),
                training=ref["training"],setup=journal.fingerprint(root/"setup/meta.json"),
                pairs=journal.fingerprint(Path(b.__file__)),tasks=b.TASKS,cues=b.CUES,
                panels=["Applications","Apps","Programs","all"],results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive")
    result = measure(args.archive.resolve())
    with args.output.open("x") as stream:
        stream.write(journal.compact(result))
