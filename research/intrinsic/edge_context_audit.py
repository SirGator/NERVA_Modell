"""H261 and H262. Independent audit of every placement, desktop action and saved state."""
import argparse
from functools import partial
import os
from pathlib import Path

import numpy as np
from .audit import require
from . import edge_context_study as lab, edge_audit as edge, shift_audit as ref
from .folder_lines import image
from .follow_lines import STEP
from .sequence_origin import raster


def extend(y,x,ids,width,margin):
    """Expand each row separately, retaining the group belonging to the original sites."""
    require(width>0 and margin>=0 and len(ids)>0 and y.shape==x.shape and
            np.all((0<=x[ids])&(x[ids]<width)),"invalid field")
    columns=x[ids,None]+np.arange(-margin,margin+1)
    valid=(0<=columns)&(columns<width)
    return np.unique((width*y[ids,None]+columns)[valid])


class Readout(ref.Readout):
    def __init__(self,lesson):
        y,x=np.divmod(np.flatnonzero(lesson.mask()),1280)
        parts=ref.optical.partition(y,x,32)
        arrays=[extend(y,x,ids,1280,2) for ids in parts]
        self.sizes=list(map(len,parts))
        self.lengths=list(map(len,arrays))
        require(self.sizes==[3240,38,371,27] and self.lengths==[6420,92,456,79]
                and len(lesson.images)==len(lesson.rows)==16,"unexpected H248 support")
        sites=np.concatenate(arrays)
        self.groups=np.split(np.arange(len(sites)),np.cumsum(self.lengths)[:-1])
        self.y,self.x=np.divmod(sites,1280)
        self.templates=np.stack([a[sites] for a in lesson.images])
        self.weights=lesson.rows

    def locations(self,gray):
        matches=ref.placements(gray<=71,self.templates,self.y,self.x,self.groups,64)
        return dict(gap=32,radius=64,context=2,groups=self.sizes,expanded=self.lengths,matches=matches)


def design(protocol):
    original=(("Brinxx","Ymint"),("Brinxy","Ymint"),("Brinyy","Xmint"),
              ("Brinyx","Xmint"),("Brinax","Ymint"),("Brinay","Xmint"))
    transfer=(("Brnx","Ymint"),("Brny","Xmint"),("Brinaax","Ymint"),("Brinaay","Xmint"),
              ("Brinaxy","Ymint"),("Brinayx","Ymint"),("Brinaxy","Xmint"),("Brinayx","Xmint"))
    require(protocol in ("H261","H262") and lab.PAIRS[protocol]==
            (original if protocol=="H261" else transfer),"unplanned names")
    questions=(43,44,44,43,44,43,43,44,43,44,44,43,44,43,43,44)
    return tuple((i//2,q) for i,q in enumerate(questions[:2*len(lab.PAIRS[protocol])]))


def transfer_trial(folder,rows,book,glyphs,bands,refs):
    i=rows[0]["trial"]
    part,task=lab.CASES["H262"][i]
    pair=lab.PAIRS["H262"][part]
    require(rows[9]["task"]==task and rows[0]["episode"]==i,"wrong transfer condition")
    q=ref.baseline.canonical(task)
    read=partial(edge.listing,pair=pair,refs=refs,length=len(pair[0]))
    t=ref.score.evaluate_pair(folder,rows,book,glyphs,bands,pair,q,read)
    letters=[edge.prompt_letters(image(folder,r["after"])[1][3*STEP:4*STEP],refs[-1])
             for r in rows[9:] if r["sent"]]
    t.update(canonical=q,spaces=0,indented=False,length=len(pair[0]),letters=letters,
             group="short" if part<2 else ("long" if part<4 else "swap"))
    return t


def swaps(folder,rows):
    result=[]
    for i,j in ((8,11),(9,10),(12,15),(13,14)):
        a,b=rows[17*i+9],rows[17*j+9]
        require(a["task"]==b["task"] and a["executed"]==b["executed"],"mismatched swap")
        left,right=raster(folder,a),raster(folder,b)
        y,x=np.nonzero(left!=right)
        require(len(y) and 281<=x.min()<291<=x.max()<301 and 283<=y.min()<=y.max()<302,
                "unexpected change outside the swapped cells")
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
    if root.name=="H261":
        return edge.assess(root,rows,bands,glyphs,mask)
    book=ref.course.lookup_score.reference(root)
    refs=edge.references(root,book,glyphs)
    trials=[transfer_trial(root/"tests",rows[j:j+17],book,glyphs,bands,refs) for j in range(0,len(rows),17)]
    listings={}
    for t in trials:
        if t["previous"]["intermediate"]:
            value=t["previous"]["listing_hash"]
            require(listings.setdefault(t["name"],value)==value,"inconsistent list")
    require(len(set(listings.values()))==len(listings),"list collision")
    counts={group:sum(t["primary"] for t in trials if t["group"]==group) for group in ("short","long","swap")}
    return trials,listings,counts,swaps(root/"tests",rows)


def audit(root):
    plan=design(root.name)
    ref.audit_study(root,root.name,lab,plan,partial(lab.gestures,root.name),assess,Path(__file__),
                    gap=32,readout=Readout,additional=(edge,lab.old,lab.build),per_protocol=True)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    ref.memory_limit(100_000_000)
    audit(cli.parse_args().archive.resolve())
