"""Neuronal selection from per-token signals. Exhaustive scoring is for verification only."""
from pathlib import Path
import json
import math
import subprocess

import numpy as np
from . import corpus as c


def select(binary,signals,mode="full",trace=False):
    c.check(mode in ("full","word","no_inner"),"unknown mode")
    items = []
    for row in signals:
        c.check(row.ndim==2 and row.shape[1]==4 and 0<len(row)<=65536 and
                np.isfinite(row).all() and np.max(np.abs(row))<=1e4,"invalid currents")
        items.append(json.dumps(dict(currents=row.tolist(),mode=mode,trace=trace),separators=(",",":")))
    data = "\n".join(items)+"\n"
    raw = subprocess.check_output([Path(binary).resolve(),"passage"],input=data,text=True)
    records = list(map(json.loads,raw.splitlines()))
    for currents,r in zip(signals,records,strict=True):
        n = len(currents)
        c.check(r["count"]==n and 0<=r["start"]<=r["end"]<n,"out of range")
        c.check(len(r["trace"])==(n if trace else 0),"bad trace length")
        c.check(math.isfinite(r["strength"]),"invalid potential")
        if n>1:
            a,b,v = r["runner"]
            c.check(0<=a<=b<n and (a,b)!=(r["start"],r["end"]) and
                    0<=r["margin"]<=r["other_end_gap"]+1e-5 and
                    math.isclose(r["strength"]-v,r["margin"],abs_tol=1e-5,rel_tol=1e-5),
                    "invalid runner-up")
        else:
            c.check(r["runner"] is None and r["margin"] is None,"spurious alternative")
    return records


def exhaustive(values,mode):
    """Float64 reference that visits all nonempty intervals in bounded tiles."""
    n = len(values)
    start,stop,inner,single = values.astype(np.float64).T
    if mode=="word":
        return sorted(((float(start[j]+stop[j]+single[j]),j,j) for j in range(n)),
                      key=lambda x:-x[0])[:2]
    if mode=="no_inner":
        inner = np.zeros(n)
    decay = math.exp(-1/64)
    prefix = np.empty(n)
    value = 0.
    for j,u in enumerate(inner):
        value = value*decay+u
        prefix[j] = value
    powers = np.exp(-np.arange(n)/64.)
    top = []
    lefts = np.arange(n)
    for begin in range(0,n,128):
        ends = np.arange(begin,min(begin+128,n))
        delta = ends[:,None]-lefts[None,:]
        matrix = (start-prefix)[None,:]*powers[delta]+(stop+prefix)[ends,None]
        matrix[delta<0] = -np.inf
        matrix[np.arange(len(ends)),ends] += single[ends]
        for _ in range(2):
            row,col = divmod(int(matrix.argmax()),n)
            if np.isfinite(matrix[row,col]):
                top.append((float(matrix[row,col]),col,row+begin))
            matrix[row,col] = -np.inf
    return sorted(top,key=lambda x:(-x[0],x[2],x[1]))[:2]


def compare(currents,mode,record):
    ranked = exhaustive(currents,mode)
    v,i,j = ranked[0]
    deviation = abs(record["strength"]-v)
    same = (i,j)==(record["start"],record["end"])
    gap_error = 0.
    if len(ranked)>1:
        gap_error = abs(record["margin"]-(v-ranked[1][0]))
    return dict(same=same,absolute_error=deviation,gap_error=gap_error)


def text_choice(ctx,record):
    start,end = record["start"],record["end"]
    return dict(answer=ctx.cut(start,end),start=ctx.starts[start],end=ctx.ends[end],
                strength=record["strength"],margin=record["margin"],
                alternative=None if record["runner"] is None else ctx.cut(*record["runner"][:2]))
