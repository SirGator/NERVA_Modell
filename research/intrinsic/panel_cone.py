"""H181. Upper bounds for z under every binary order with at least 65 recorded blocks.

Only exact integer arithmetic. The two sets of six scaled corners may include impossible
courses. Negativity on this superset suffices for every realizable histogram.
"""
import argparse
from itertools import product
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import panel_order as order, panel_boundary as b
from .audit import require

LENGTH = order.MAX_BLOCKS+1
SCALE = 2*LENGTH
# In each triangle vertex, the three nonconstant weights sum to SCALE before
# the first/last-symbol corrections. Bound intermediate dot products by the
# absolute weights, including the possibly negative endpoint corrections.
BOUND = 2*192+(SCALE+8)*48
require(4 * BOUND**2 * 255 * 1024 * 4096 < 2**63,"absolute sum of cross terms")


def corners(first,last,side):
    require(first in ("A","B") and last in ("A","B"),"endpoints")
    d = int(last == "B")-int(first == "B")
    # Scaled coordinates u=#A/L, r=#AB/L, t=1/L.
    require(side in (0,1),"frequency half")
    for t in (0,2):
        for u,r in ((side*SCALE,0),(LENGTH,LENGTH),(LENGTH,0)):
            yield [t,t*int(first=="A"),t*int(first=="B"),u-r-t*int(last=="A"),
                   r,r-d*t,SCALE-u-r-t*int(first=="B")]


def certificate(n,x,z,p,q):
    # n, x, z, p each include the same scaling by SCALE.
    require(all(v.dtype == np.int64 for v in (n,x,z,p,q)) and
            n.shape == z.shape == (6,) and x.shape == p.shape == (6,4096)
            and q.shape == (12,4096) and 0 <= q.min() <= q.max() <= 255,"shapes")
    for v,m in ((n,1),(x,255),(z,1024),(p,255*1024)):
        require(-m*BOUND <= v.min() <= v.max() <= m*BOUND,"vertex bounds")
    y = n[None,:,None]*q[:,None,:]-x
    lo,hi = y.min(axis=1),y.max(axis=1)
    fixed = (lo > 0).astype(np.int64)-(hi < 0)
    unknown = (fixed == 0) & ((lo != 0) | (hi != 0))
    directed = n[:,None,None]*p[None,:,:]-z[:,None,None]*x[None,:,:]
    pairs = np.triu_indices(6)
    sym = (directed+directed.transpose(1,0,2))[pairs]
    bounds = fixed @ sym.T + unknown @ np.abs(sym).T
    return [dict(task=t,uncertain=int(unknown[i].sum()),upper=bounds[i].tolist(),
                 maximum=int(bounds[i].max())) for i,t in enumerate(b.TASKS)]


def measure(root):
    prior,blocks,_,_ = b.archive(root)
    x,z,p = order.basis(prior,blocks)
    q = b.previews(root)
    require(b.CUES == "pz" and order.EDGES == ("AA","AB","BA","BB"),"basis")
    reports = []
    for first,last,side in product("AB","AB",(0,1)):
        weights = np.array(list(corners(first,last,side)),dtype=np.int64)
        sizes = np.array([192]+[48]*6,dtype=np.int64)
        require((np.abs(weights)@sizes).max() <= BOUND,"absolute weights")
        rows = certificate(weights@sizes,weights@x,weights@z[:,1],weights@p[:,1],q)
        reports.append(dict(first=first,last=last,side=side,weights=weights.tolist(),rows=rows,
                            maximum=max(v["maximum"] for v in rows)))
    return dict(protocol="H181",length=LENGTH,scale=SCALE,cue="z",source=journal.fingerprint(Path(__file__)),
                training=journal.fingerprint(root/"train/meta.json"),setup=journal.fingerprint(root/"setup/meta.json"),
                basis=journal.fingerprint(Path(order.__file__)),pairs=journal.fingerprint(Path(b.__file__)),
                reports=reports,strict=all(v["maximum"] < 0 for v in reports))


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
    for summary in result["reports"]:
        print(summary["first"],summary["last"],summary["side"],summary["maximum"],[v["maximum"] for v in summary["rows"]])
    print("strict",result["strict"])
