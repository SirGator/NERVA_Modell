"""H268/H269. Check learned extents, retinal matches, paired stimuli and visible keys."""
import argparse
from functools import partial
import os
from pathlib import Path

import numpy as np
from .audit import require
from . import edge_context_audit as prior, margin_study as lab, edge_audit as edge, shift_audit as ref
from .folder_lines import image
from .follow_lines import STEP
from .sequence_origin import raster


def widths(limits):
    require(len(limits)==4 and all(2<=min(l,r)<=max(l,r)<=16 and 0<=n<=136 for l,r,n in limits),
            "invalid optical limits")
    return [[2+l-min(l,r),2+r-min(l,r)] for l,r,_ in limits]


def support(y,x,ids,left,right,width=1280):
    require(len(ids)>0 and left>=0 and right>=0 and np.all((0<=x[ids])&(x[ids]<width)),
            "invalid field")
    columns=x[ids,None]+np.arange(-left,right+1)
    return np.unique((width*y[ids,None]+columns)[(columns>=0)&(columns<width)])


class Readout(ref.Readout):
    def __init__(self,lesson,*,margins):
        y,x=np.divmod(np.flatnonzero(lesson.mask()),1280)
        parts=ref.optical.partition(y,x,32)
        arrays=[support(y,x,ids,*m) for ids,m in zip(parts,margins,strict=True)]
        self.margins=margins
        self.sizes=list(map(len,parts))
        self.lengths=list(map(len,arrays))
        require(self.sizes==[3240,38,371,27] and self.lengths==[6420,136,456,219]
                and len(lesson.images)==len(lesson.rows)==16,"unexpected calibrated fields")
        sites=np.concatenate(arrays)
        self.groups=np.split(np.arange(len(sites)),np.cumsum(self.lengths)[:-1])
        self.y,self.x=np.divmod(sites,1280)
        self.templates=np.stack([a[sites] for a in lesson.images])
        self.weights=lesson.rows

    def locations(self,gray):
        matches=ref.placements(gray<=71,self.templates,self.y,self.x,self.groups,64)
        return dict(gap=32,radius=64,context=2,groups=self.sizes,expanded=self.lengths,
                    margins=self.margins,matches=matches)


def starts(line):
    ink=line[:,1:801].reshape(STEP,80,10,3).any(axis=(0,2,3))
    return np.flatnonzero(ink & ~np.r_[False,ink[:-1]]).tolist()


def trial(folder,rows,book,glyphs,bands,refs):
    i=rows[0]["trial"]
    part,task=lab.CASES["H269"][i]
    pair=lab.PAIRS["H269"][part]
    require(rows[9]["task"]==task and rows[0]["episode"]==i,"wrong transfer condition")
    q=ref.baseline.canonical(task)
    read=partial(edge.listing,pair=pair,refs=refs,length=len(pair[0]))
    t=ref.score.evaluate_pair(folder,rows,book,glyphs,bands,pair,q,read)
    letters=[edge.prompt_letters(image(folder,r["after"])[1][3*STEP:4*STEP],refs[-1])
             for r in rows[9:] if r["sent"]]
    screen=image(folder,rows[9]["image"])[1]
    columns=[starts(screen[k*STEP:(k+1)*STEP]) for k in (1,2)]
    t.update(canonical=q,spaces=0,indented=False,length=len(pair[0]),letters=letters,
             group=("short","long","wide","spaced")[part//2],columns=columns)
    return t


def swaps(folder,rows):
    result=[]
    for i,j in ((0,3),(1,2),(4,7),(5,6),(8,11),(9,10),(12,15),(13,14)):
        a,b=rows[17*i+9],rows[17*j+9]
        require(a["task"]==b["task"] and a["executed"]==b["executed"],"mismatched swap")
        left,right=raster(folder,a),raster(folder,b)
        y,x=np.nonzero(left!=right)
        word=lab.PAIRS["H269"][i//2][0]
        require(len(y) and 283<=y.min()<=y.max()<302 and
                set((x-231)//10)=={word.index(c) for c in "xy"},"changes outside swapped letters")
        signals=[r["net"]["binding"] for r in (a,b)]
        positions=[r["net"]["displacement"] for r in (a,b)]
        hits=[[m["unit"] for m in d["matches"]] for d in positions]
        result.append(dict(prior=i,trial=j,task=a["task"],changed=len(y),binding=signals,
                           binary=int(np.count_nonzero((left<=71)!=(right<=71))),
                           same_signals=signals[0]==signals[1],same_units=hits[0]==hits[1],
                           same_locations=positions[0]==positions[1],displacement=positions,
                           sent=[a["sent"],b["sent"]]))
    return result


def assess(root,rows,bands,glyphs,mask):
    if root.name=="H268":
        return prior.assess(root,rows,bands,glyphs,mask)
    book=ref.course.lookup_score.reference(root)
    refs=edge.references(root,book,glyphs)
    trials=[trial(root/"tests",rows[j:j+17],book,glyphs,bands,refs) for j in range(0,len(rows),17)]
    listings={}
    for t in trials:
        if t["previous"]["intermediate"]:
            value=t["previous"]["listing_hash"]
            require(listings.setdefault(t["name"],value)==value,"inconsistent list")
    require(len(set(listings.values()))==len(listings),"list collision")
    counts={group:sum(t["primary"] for t in trials if t["group"]==group)
            for group in ("short","long","wide","spaced")}
    return trials,listings,counts,swaps(root/"tests",rows)


def audit(root):
    plan=prior.design("H262")
    require(lab.PAIRS=={"H268":prior.lab.PAIRS["H262"],
                        "H269":(("Braxy","Ymint"),("Brayx","Ymint"),("Branaxy","Xmint"),
                                ("Branayx","Xmint"),("Braanaxy","Xmint"),("Braanayx","Xmint"),
                                ("Brixiy","Ymint"),("Briyix","Ymint"))},"unplanned transfer")
    limits=lab.build.header(root/"course.nvm")["binding"]["margins"]
    require(limits==lab.verify(root)["limits"],"calibration provenance")
    ref.audit_study(root,root.name,lab,plan,partial(lab.gestures,root.name),assess,Path(__file__),
                    gap=32,readout=partial(Readout,margins=widths(limits)),
                    additional=(edge,prior,lab.old,lab.build),per_protocol=True)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    ref.memory_limit(100_000_000)
    audit(cli.parse_args().archive.resolve())
