"""EFR1 diagnostic replay. Test fixed input composition, verify trajectories and count signal paths."""
import argparse
import json
from pathlib import Path
import numpy as np
from .audit import require
from . import retinal_regions as r


def exchange(pick,retina,rng):
    # Shuffle membership within copies of each identical afferent.
    index=np.argsort(retina,kind="stable").reshape(256,-1)
    other=np.zeros_like(pick)
    other[index]=rng.permuted(pick[index],axis=1)
    require(np.array_equal(np.bincount(retina[pick],minlength=256),
                           np.bincount(retina[other],minlength=256)),"input composition")
    return other


def trace(root,program,observations,row,frames,question):
    n,seed,arm=(row[k] for k in ("n","seed","arm"))
    file=root/f"{n}-{seed}-{arm}.npz"
    require(r.sha(file)==row["observations"],"record checksum")
    rng=np.random.default_rng(819)
    seq=np.vstack([np.tile(frames[:16],(12,1)),[rng.permutation(f) for f in frames[:16]]])
    a=np.load(file)
    retina,group,chosen=a["retina"],a["group"],a["chosen"]
    events,responses=a["events"],a["steps"]
    flow=[]
    matched=[]
    with r.tissue(program,n,seed,arm) as (state,send):
        base=np.array(state["source"])
        require(np.array_equal(base,a["initial_sources"]) and np.array_equal(state["retina"],retina),
                "initial snapshot")
        for start in range(0,len(seq),4):
            src=r.validated(state,n,base)
            cross=group[src]!=group[:,None]
            batch=seq[start:start+4]
            replay=send(batch,learn=True)
            state=replay["state"]
            for i,(frame,step) in enumerate(zip(batch,replay["steps"],strict=True),start):
                expect=[step["frame"],*step["spikes"],step["increments"],step["exchanges"]]
                require(np.array_equal(events[i],expect) and np.array_equal(responses[i],step["response"]),
                        "developmental divergence")
                # At the first pulse there are no recurrent arrivals. A 21-unit volley
                # is suprathreshold for each directly stimulated cell, even in D.
                first=frame[retina]
                require(step["spikes"][0]==int(first.sum()),"initial volley")
                arrivals=first[src]
                flow.append([int(arrivals.sum()),int(arrivals[cross].sum()),
                             int(responses[i,chosen].sum()),int(chosen.sum())])
            if start+4 in (16,192,208):
                phase={16:"early",192:"late",208:"disturbed"}[start+4]
                for key in ("source","threshold","levels"):
                    value=a[phase+"_"+("sources" if key=="source" else key)]
                    require(np.array_equal(value,np.asarray(state[key],dtype=value.dtype)),"snapshot divergence")
            if start+4==192:
                src=np.array(state["source"])
                expected=frames[16:,retina]
                baseline=a["late_response"][16:]
                preferred=question[16:]==(row["contrast"]>=0)
                rng=np.random.default_rng(seed+271)
                for _ in range(4):
                    other=exchange(chosen,retina,rng)
                    after=r.probe(send,frames[16:],retina,other[src])
                    losses=[r.balanced(expected[k],baseline[k])-r.balanced(expected[k],after[k])
                            for k in (preferred,~preferred)]
                    matched.append([*losses,float(other[chosen].mean())])
    np.savez_compressed(observations/file.name,flow=np.array(flow),matched=np.array(matched))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("program",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    meta=json.loads((args.archive/"provenance.json").read_text())
    require(r.sha(args.program)==meta["program"] and r.sha(args.archive/"retina.npz")==meta["retina"],
            "replay origin")
    retina=np.load(args.archive/"retina.npz")
    rows=list(map(json.loads,(args.archive/"runs.jsonl").read_text().splitlines()))
    require(len(rows)==36,"incomplete series")
    for row in rows:
        trace(args.archive,args.program,args.output,row,retina["frames"],retina["question"])
        print(row["n"],row["seed"],row["arm"],flush=True)
