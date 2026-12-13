"""Reconstruct local completion and all three retinal responses without motor feedback."""
from pathlib import Path
import numpy as np
from .audit import require
from . import margin_audit as baseline, retinal_bridge as bridge
from .sequence_origin import raster


def activate(patterns,bank,spikes,offsets,competitive):
    """The rival bound applies independently to each nonwinning population."""
    activity=[]
    for links,places in zip(bank,offsets,strict=True):
        counts=[sum(int(spikes[i]) for i in ids) for ids in links]
        n=list(map(len,links))
        winners=[i for i,k in enumerate(n) if k and 4*counts[i]>=3*k]
        winner=None
        if not any(places) and len(winners)==1:
            candidate=winners[0]
            if not competitive or all(i==candidate or 4*c<=n[i] for i,c in enumerate(counts)):
                winner=candidate
        activity.append(dict(active=counts,available=any(places),winner=winner))
    accepted=[]
    for unit,fields in enumerate(zip(*offsets,strict=True)):
        holes=[g for g,v in enumerate(fields) if not v]
        if len(holes)>1:
            continue
        if all(patterns[g][unit]==activity[g]["winner"] for g in holes):
            accepted.append(dict(unit=unit,offsets=list(fields)))
    if not competitive:
        require((activity,accepted)==bridge.activate(patterns,bank,spikes,offsets),"activation disagreement")
    return activity,accepted


def signals(program,root,folder,rows,modes):
    data=baseline.lab.k.read(root/"retina.json")
    pixels={}
    for row in rows:
        key=row["sensor"]
        if key not in pixels:
            pixels[key]=(raster(folder,row).ravel()[data["sites"]]<=71).astype(np.uint8)
    inputs=np.stack(list(pixels.values()))
    observations=bridge.responses(program,root,inputs,modes)
    tables={}
    for mode,fired in observations.items():
        require(fired.shape==(len(inputs),1024) and (fired<=1).all(),"retinal dimensions")
        tables[mode]={}
        for sample,bits in zip(inputs,fired,strict=True):
            stored=tables[mode].setdefault(sample.tobytes(),bits)
            require(np.array_equal(stored,bits),"non-reproducible frozen response")
    return data,tables


class Optics:
    def __init__(self,root,learned,table,mode):
        self.data,self.table,self.mode=learned,table,mode
        self.competitive=root.name=="H273"
        self.layout=bridge.Layout(Path(root)/"course.nvm")
        require([p.tolist() for p in self.layout.patterns]==learned["patterns"],"field indexing")

    def read(self,gray,plain):
        key=(gray.ravel()[self.data["sites"]]<=71).astype(np.uint8).tobytes()
        bits=self.table[key]
        act,matches=activate(self.data["patterns"],self.data["links"],bits,
                             self.layout.offsets(gray),self.competitive)
        literal=[m for m in matches if all(m["offsets"])]
        require(literal==plain["matches"],"lost literal hit")
        regional=dict(fired=np.flatnonzero(bits).tolist(),cut=bridge.MODES.index(self.mode),groups=act)
        return dict(plain,matches=matches,regional=regional)


class Readout(baseline.Readout):
    def __init__(self,lesson,*,margins,optics):
        super().__init__(lesson,margins=margins)
        self.optics=optics

    def locations(self,gray):
        return self.optics.read(gray,super().locations(gray))
