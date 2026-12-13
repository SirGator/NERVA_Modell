"""EFR1 sensitivity check. Exchange as many cells as possible within each receptor stratum."""
import argparse
import json
from pathlib import Path
import numpy as np
from .audit import require
from . import retinal_regions as r


def farthest(pick,retina,rng):
    width=len(pick)//256
    require(width>0 and np.array_equal(np.bincount(retina),np.full(256,width)),"sensor replication")
    index=np.argsort(retina,kind="stable").reshape(256,width)
    k=pick[index].sum(1)
    # First prefer cells outside the original set, then break ties at random.
    rank=pick[index]+rng.random(index.shape)
    chosen=np.argsort(rank,axis=1).argsort(axis=1)<k[:,None]
    other=np.zeros_like(pick)
    other[index]=chosen
    minimum=np.maximum(0,2*k-width)
    require(np.array_equal(other[index].sum(1),k) and
            np.array_equal((other & pick)[index].sum(1),minimum),"minimum overlap")
    return other


def measure(root,program,frames,question,row):
    n,seed,arm=(row[k] for k in ("n","seed","arm"))
    file=root/f"{n}-{seed}-{arm}.npz"
    require(r.sha(file)==row["observations"],"record checksum")
    a=np.load(file)
    idx,pick=a["retina"],a["chosen"]
    rng=np.random.default_rng(seed+273)
    preferred=question[16:]==(row["contrast"]>=0)
    actual=frames[16:,idx]
    losses=[]
    with r.tissue(program,n,seed,arm) as (state,send):
        require(np.array_equal(state["retina"],idx),"input map")
        for _ in range(12):
            new=send(frames[:16],learn=True)["state"]
        src=np.array(new["source"])
        baseline=r.probe(send,frames[16:],idx)
        require(np.array_equal(src,a["late_sources"]) and np.array_equal(baseline,a["late_response"][16:]),
                "frozen probe")
        for _ in range(4):
            other=farthest(pick,idx,rng)
            after=r.probe(send,frames[16:],idx,other[src])
            losses.append([r.balanced(actual[k],baseline[k])-r.balanced(actual[k],after[k])
                           for k in (preferred,~preferred)])
    first,second=np.mean(losses,axis=0)
    left,right=row["cut"]["cells"][:2]
    return dict(n=n,seed=seed,arm=arm,selected=int(pick.sum()),minimum=int(other[pick].sum()),
                overlap=float(other[pick].mean()),controls=losses,adjusted=float(left-right-first+second))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("program",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    meta=json.loads((args.archive/"provenance.json").read_text())
    require(r.sha(args.program)==meta["program"] and r.sha(args.archive/"retina.npz")==meta["retina"],
            "replay origin")
    eye=np.load(args.archive/"retina.npz")
    rows=list(map(json.loads,(args.archive/"runs.jsonl").read_text().splitlines()))
    require(len(rows)==36,"incomplete series")
    with args.output.open("x") as f:
        for row in rows:
            result=measure(args.archive,args.program,eye["frames"],eye["question"],row)
            print(json.dumps(result,allow_nan=False),file=f,flush=True)
