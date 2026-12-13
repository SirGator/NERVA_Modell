"""EFR1. Offline probes of matched connected graphs, kept outside the VM controller."""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import random
import subprocess

import igraph as ig
import numpy as np
from intrinsic.audit import require
from intrinsic.sequence_origin import archive, raster


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def images(root):
    data=[]
    for tag in ("H268","H269"):
        folder=root/tag/"tests"
        _,audit,rows=archive(root/tag,"tests")
        selected=rows[9::17]
        require(audit["windows"]==272 and len(selected)==16 and
                all(r["slot"]==9 for r in selected),"incomplete recording")
        data.append(np.stack([raster(folder,r)<=71 for r in selected]).reshape(16,-1))
    # Uniform sample without replacement, fitted on H268 alone. No coordinates enter the tissue.
    varied=np.flatnonzero(data[0].any(0) & ~data[0].all(0))
    sites=np.random.default_rng(271).choice(varied,256,replace=False)
    return np.vstack(data)[:,sites].astype(np.uint8),sites,len(varied)


@contextmanager
def tissue(program,n,seed,arm):
    with subprocess.Popen([program,str(n),str(seed),arm],text=True,stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as runner:
        def send(frames,learn=False,cut=None):
            item=dict(learn=learn,frames=frames.tolist())
            if cut is not None:
                item["cut"]=np.packbits(cut,axis=1,bitorder="little").ravel().tolist()
            runner.stdin.write(json.dumps(item)+"\n")
            runner.stdin.flush()
            return json.loads(runner.stdout.readline())
        try:
            yield json.loads(runner.stdout.readline()),send
        finally:
            runner.stdin.close()
    require(runner.returncode==0,"neural process failed")


def validated(state,n,base):
    src=np.array(state["source"])
    require(src.shape==(n,8) and src.min()>=0 and src.max()<n
            and not (src==np.arange(n)[:,None]).any()
            and (np.diff(np.sort(src,axis=1),axis=1)>0).all(),"graph budget")
    require((src[:,0]==base[:,0]).all(),"broken scaffold")
    at=0
    for i in range(1,n+1):
        at=src[at,0]
        require((at==0)==(i==n),"cycle length")
    return src


def communities(src,seed):
    n=len(src)
    edges=np.column_stack((src.ravel(),np.repeat(np.arange(n),8)))
    graph=ig.Graph(n,edges,directed=False)
    ig.set_random_number_generator(random.Random(seed))
    found=graph.community_multilevel()
    group=np.array(found.membership)
    mixed=np.random.default_rng(seed).permutation(group)
    return group,dict(groups=len(found),q=found.modularity,permuted=graph.modularity(mixed.tolist()))


def probe(send,frames,retina,cut=None):
    """Four disjoint whole-pixel masks. Read exclusively the missing afferents."""
    hidden=np.arange(256)%4
    masked=frames[:,None,:]*(hidden!=np.arange(4)[:,None])
    result=np.array(send(masked.reshape(-1,256),cut=cut),dtype=np.uint8)
    spikes=result.reshape(len(frames),4,len(retina))
    return spikes[:,hidden[retina],np.arange(len(retina))]


def balanced(actual,pred):
    require(actual.shape==pred.shape and actual.min()==0 and actual.max()==1,"pixel classes")
    return float((pred[actual==1].mean()+1.-pred[actual==0].mean())/2.)


def select(group,spikes,question):
    # The selection step never inspects the transfer probes.
    sizes=np.bincount(group)
    delta=spikes[question].mean(0)-spikes[~question].mean(0)
    effect=np.bincount(group,weights=delta)/sizes
    choices=np.flatnonzero(sizes>=np.median(sizes))
    which=choices[np.argmax(np.abs(effect[choices]))]
    return group==which,float(effect[which])


def lesion(send,frames,retina,truth,baseline,src,group,pick,preferred,seed):
    rng=np.random.default_rng(seed+109)
    def loss(cut):
        after=probe(send,frames,retina,cut)
        return np.array([balanced(truth[k],baseline[k])-balanced(truth[k],after[k])
                         for k in (preferred,~preferred,np.ones(len(frames),bool))])
    cross=group[src]!=group[:,None]
    cells=loss(pick[src])
    links=loss(cross)
    random_cells=np.stack([loss(rng.permutation(pick)[src]) for _ in range(4)])
    # Keep the number of interrupted contacts fixed separately for each receiving neuron.
    random_links=np.stack([loss(rng.permuted(cross,axis=1)) for _ in range(4)])
    extra=cells-random_cells.mean(0)
    return dict(cells=cells.tolist(),links=links.tolist(),random_cells=random_cells.tolist(),
                random_links=random_links.tolist(),cross_count=int(cross.sum()),
                outgoing=int(pick[src].sum()),specific=float(extra[0]-extra[1]),
                cooperation=float(links[2]-random_links[:,2].mean()))


def run(program,n,seed,arm,frames,question,output):
    rng=np.random.default_rng(819)
    noise=np.stack([rng.permutation(f) for f in frames[:16]])
    result=dict(n=n,seed=seed,arm=arm,checkpoints={})
    arrays={}
    with tissue(program,n,seed,arm) as (state,send):
        base=np.array(state["source"])
        retina=np.array(state["retina"])
        require(np.all(np.bincount(retina)==n//256) and len(set(retina))==256,"unbalanced retina")
        result["initial"]=hashlib.sha256(json.dumps(state,sort_keys=True).encode()).hexdigest()
        truth=frames[:,retina]
        arrays["retina"]=retina
        steps=[]
        for time,batch in (("initial",None),("early",frames[:16]),
                           ("late",np.tile(frames[:16],(11,1))),("disturbed",noise)):
            if batch is not None:
                trained=send(batch,learn=True)
                steps.extend(trained["steps"])
                state=trained["state"]
            src=validated(state,n,base)
            require(state["seen"]==len(steps) and (arm!="A" or np.array_equal(src,base)),"timeline")
            spikes=probe(send,frames,retina)
            arrays[time+"_response"]=spikes
            arrays[time+"_sources"]=src
            arrays[time+"_levels"]=np.array(state["levels"],np.uint8)
            arrays[time+"_threshold"]=np.array(state["threshold"],np.float32)
            metrics=dict(known=balanced(truth[:16],spikes[:16]),
                         transfer=balanced(truth[16:],spikes[16:]),
                         changed=int((src!=base).sum()),firing=float(spikes.mean()),
                         confirmed=int((arrays[time+"_levels"]==2).sum()))
            result["checkpoints"][time]=metrics
            if time=="late":
                group,topology=communities(src,seed)
                chosen,contrast=select(group,spikes[:16],question[:16])
                new=spikes[16:,chosen].mean(1)
                contrast_new=float(new[question[16:]].mean()-new[~question[16:]].mean())
                result.update(topology,chosen=int(chosen.sum()),contrast=contrast,contrast_new=contrast_new,
                              same_sign=bool(contrast*contrast_new>0))
                result["cut"]=lesion(send,frames[16:],retina,truth[16:],spikes[16:],src,group,
                                     chosen,question[16:]==(contrast>=0),seed)
                require(np.array_equal(probe(send,frames,retina),spikes),"probe modified tissue")
                arrays.update(group=group,chosen=chosen)
            if time in ("late","disturbed"):
                metrics["within"]=float((group[src]==group[:,None]).mean())
        arrays["steps"]=np.array([s.pop("response") for s in steps],np.uint8)
        arrays["events"]=np.array([[s["frame"],*s["spikes"],s["increments"],s["exchanges"]]
                                  for s in steps],np.int64)
        result["replacements"]=int(arrays["events"][:192,-1].sum())
        result["disturbance_replacements"]=int(arrays["events"][192:,-1].sum())
    np.savez_compressed(output,**arrays)
    result["observations"]=sha(output)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("program",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    frames,sites,available=images(args.archive)
    questions=[]
    for tag in ("H268","H269"):
        _,_,rows=archive(args.archive/tag,"tests")
        tasks=[r["task"] for r in rows[9::17]]
        require(tasks.count(43)==tasks.count(44)==8,"question balance")
        questions.extend(t==43 for t in tasks)
    question=np.array(questions)
    np.savez_compressed(args.output/"retina.npz",sites=sites,frames=frames,question=question)
    source=Path(__file__).resolve()
    provenance={"numpy":np.__version__,"igraph":ig.__version__,"program":sha(args.program),
                "study":sha(source),"neural":sha(source.parents[1]/"examples/retinal_regions.rs"),
                "audits":[sha(args.archive/h/"tests/audit.json") for h in ("H268","H269")],
                "varied":available,"retina":sha(args.output/"retina.npz")}
    (args.output/"provenance.json").write_text(json.dumps(provenance,indent=2)+"\n")
    with (args.output/"runs.jsonl").open("x") as f:
        for n in (1024,4096,16384):
            for seed in (71,83,97):
                initial=set()
                for arm in "ABCD":
                    output=args.output/f"{n}-{seed}-{arm}.npz"
                    row=run(args.program,n,seed,arm,frames,question,output)
                    initial.add(row["initial"])
                    require(len(initial)==1,"initial state differs across conditions")
                    print(json.dumps(row,allow_nan=False),file=f,flush=True)
                    print(n,seed,arm,row["groups"],row["checkpoints"]["late"]["transfer"],flush=True)


if __name__=="__main__":
    main()
