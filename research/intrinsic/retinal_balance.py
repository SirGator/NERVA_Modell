"""EFR1b. Balance the two external sampling areas, keeping the EFR1 tissue unchanged."""
import argparse
import json
from pathlib import Path
import numpy as np
from . import retinal_regions as r
from .audit import require


def stratified(root):
    data=[]
    for tag in ("H268","H269"):
        folder=root/tag/"tests"
        _,audit,rows=r.archive(root/tag,"tests")
        require(audit["windows"]==272 and len(rows)==272,"recording")
        data.append(np.stack([r.raster(folder,row)<=71 for row in rows[9::17]]).reshape(16,-1))
    candidates=np.flatnonzero(data[0].any(0) & ~data[0].all(0))
    y=candidates//1280
    question=candidates[(80<=y)&(y<135)]
    listing=candidates[(265<=y)&(y<350)]
    require((len(question),len(listing),len(candidates))==(3240,255,3495),"sampling geometry")
    rng=np.random.default_rng(272)
    selected=np.concatenate([rng.choice(ids,128,replace=False) for ids in (question,listing)])
    rng.shuffle(selected)
    return np.vstack(data)[:,selected].astype(np.uint8),selected


def repeat(root,program,output):
    output.mkdir(parents=True,exist_ok=False)
    frames,sites=stratified(root)
    questions=[]
    for tag in ("H268","H269"):
        _,_,rows=r.archive(root/tag,"tests")
        tasks=[row["task"] for row in rows[9::17]]
        require(tasks.count(43)==tasks.count(44)==8,"task labels")
        questions.extend(t==43 for t in tasks)
    question=np.array(questions)
    np.savez_compressed(output/"retina.npz",sites=sites,frames=frames,question=question)
    source=Path(__file__).resolve()
    provenance={"numpy":np.__version__,"igraph":r.ig.__version__,"program":r.sha(program),
                "study":r.sha(Path(r.__file__)),"balance":r.sha(source),
                "neural":r.sha(source.parents[1]/"examples/retinal_regions.rs"),
                "audits":[r.sha(root/h/"tests/audit.json") for h in ("H268","H269")],
                "retina":r.sha(output/"retina.npz")}
    (output/"provenance.json").write_text(json.dumps(provenance,indent=2)+"\n")
    with (output/"runs.jsonl").open("x") as f:
        for n in (1024,4096,16384):
            for seed in (71,83,97):
                for arm in "ABCD":
                    row=r.run(program,n,seed,arm,frames,question,output/f"{n}-{seed}-{arm}.npz")
                    print(json.dumps(row,allow_nan=False),file=f,flush=True)
                    print(n,seed,arm,row["groups"],row["checkpoints"]["late"]["transfer"],flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("program",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    repeat(args.archive,args.program,args.output)
