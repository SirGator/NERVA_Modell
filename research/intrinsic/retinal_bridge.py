"""H272. Unlabelled coactivation of earlier retinal spikes and exact visual templates."""
from pathlib import Path
import numpy as np
from observatory import journal
from .audit import require
from . import margin_audit as baseline, retinal_regions as tissue, retinal_overlap as overlap
from .anticipation_study import header
from .sequence_origin import archive, raster

SHA=journal.fingerprint
MODES=("joined","cut","matched")


class Layout:
    """Only optical coordinates and contrasts. Never inspect a template's output weights."""
    def __init__(self,path):
        binding=header(path)["binding"]
        def plane(key):
            return np.unpackbits(np.asarray(binding[key],dtype="<u8").view(np.uint8),
                                 bitorder="little").astype(bool)
        mask=plane("varying")
        y,x=np.divmod(np.flatnonzero(mask),1280)
        templates=np.repeat(plane("base")[None,:],len(binding["units"]),axis=0)
        for t,unit in zip(templates,binding["units"],strict=True):
            t[unit["different"]] ^= True
        parts=baseline.ref.optical.partition(y,x,32)
        ids=[baseline.support(y,x,part,*width)
             for part,width in zip(parts,baseline.widths(binding["margins"]),strict=True)]
        self.centres=[templates[:,sites] for sites in ids]
        self.coords=[np.divmod(sites,1280) for sites in ids]
        self.patterns=[np.unique(s,axis=0,return_inverse=True)[1] for s in self.centres]

    def offsets(self,gray):
        fields=[]
        for (y,x),templates in zip(self.coords,self.centres,strict=True):
            matches=baseline.ref.placements(gray<=71,templates,y,x,[np.arange(len(x))],64)
            group=[[] for _ in templates]
            for m in matches:
                group[m["unit"]]=m["offsets"][0]
            fields.append(group)
        return fields


def contacts(pattern,spikes,exact):
    """Two confirmations per afferent, local competition only within one visual field."""
    n=spikes.shape[1]
    strength=np.zeros((int(pattern.max())+1,n),np.uint8)
    for fired,units in zip(spikes,exact,strict=True):
        for p in set(pattern[list(units)].tolist()):
            strength[p]=np.minimum(2,strength[p]+fired)
    confirmed=strength==2
    shared=confirmed.sum(0)>1
    return [np.flatnonzero(row & ~shared).tolist() for row in confirmed]


def activate(patterns,bank,spikes,offsets):
    outputs=[]
    for pattern,links,places in zip(patterns,bank,offsets,strict=True):
        activity=[int(spikes[ids].sum()) for ids in links]
        winners=[i for i,(v,ids) in enumerate(zip(activity,links,strict=True))
                 if ids and 4*v>=3*len(ids)]
        winner=winners[0] if not any(places) and len(winners)==1 else None
        outputs.append(dict(active=activity,available=any(places),winner=winner))
    accepted=[]
    for j,columns in enumerate(zip(*offsets,strict=True)):
        missing=[g for g,v in enumerate(columns) if not v]
        if not missing or (len(missing)==1 and outputs[missing[0]]["winner"]==patterns[missing[0]][j]):
            accepted.append(dict(unit=j,offsets=list(columns)))
    return outputs,accepted


def frozen(program,root):
    path=root.parent.parent/"Regionalization/EFR1b"
    meta=baseline.lab.k.read(path/"provenance.json")
    require(SHA(path/"retina.npz")==meta["retina"] and SHA(program)==meta["program"],"EFR1b source")
    row,=[r for r in baseline.lab.k.h.lines(path/"runs.jsonl") if
          (r["n"],r["seed"],r["arm"])==(1024,71,"B")]
    require(SHA(path/"1024-71-B.npz")==row["observations"],"EFR1b development")
    eye=np.load(path/"retina.npz")
    a=np.load(path/"1024-71-B.npz")
    return eye,a


def masks(a):
    target=a["chosen"]
    other=overlap.farthest(target,a["retina"],np.random.default_rng(273))
    src=a["late_sources"]
    return dict(joined=np.zeros_like(src,bool),cut=target[src],matched=other[src])


def responses(program,root,inputs,modes):
    eye,a=frozen(program,root)
    cuts=masks(a)
    with tissue.tissue(program,1024,71,"B") as (state,send):
        require(np.array_equal(state["retina"],a["retina"]),"changed sensor mapping")
        for t in range(12):
            data=send(eye["frames"][:16],learn=True)
            require(np.array_equal([step["response"] for step in data["steps"]],
                                   a["steps"][16*t:16*t+16]),"changed training")
        for key in ("levels","threshold","sources"):
            require(np.array_equal(data["state"][key.rstrip("s") if key=="sources" else key],
                                   a["late_"+key]),"changed checkpoint")
        return {key:np.asarray(send(inputs,cut=cuts[key]),np.uint8) for key in modes}


def learn(root,program):
    eye,a=frozen(program,root)
    history=root.parent/"H268"
    _,audit,rows=archive(history,"tests")
    require(len(rows)==audit["windows"]==272 and SHA(history/"course.nvm")==SHA(root.parent/"H267/course.nvm"),
            "wrong passive history")
    layout=Layout(history/"course.nvm")
    sites=eye["sites"]
    observed={}
    exact=[]
    inputs=[]
    for row in rows:
        key=row["sensor"]
        if key not in observed:
            gray=raster(history/"tests",row)
            coords=layout.offsets(gray)
            hits=[j for j,fields in enumerate(zip(*coords,strict=True)) if all(fields)]
            observed[key]=(hits,(gray.ravel()[sites]<=71).astype(np.uint8))
        hits,pixels=observed[key]
        exact.append(hits)
        inputs.append(pixels)
    inputs=np.stack(inputs)
    require(np.array_equal(inputs[9::17],eye["frames"][:16]),"training origin")
    spikes=responses(program,root,inputs,["joined"])["joined"]
    links=[contacts(p,spikes,exact) for p in layout.patterns]
    result=dict(sites=sites.tolist(),sources=a["late_sources"].tolist(),levels=a["late_levels"].tolist(),
                patterns=[p.tolist() for p in layout.patterns],links=links,
                cuts=[np.packbits(v,axis=1,bitorder="little").ravel().tolist() for v in masks(a).values()])
    return result,dict(frames=len(inputs),distinct=len(observed),exact=sum(bool(x) for x in exact),
                       counts=[[len(v) for v in group] for group in links],history=SHA(history/"tests/audit.json"),
                       program=SHA(program),target=int(a["chosen"].sum()))
