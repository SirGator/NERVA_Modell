#!/usr/bin/env python3
"""Independent H181 bound by a 6-vertex prism, using Python integers throughout the certificate.

Usage: OPENBLAS_NUM_THREADS=1 nice -n 15 python -B -m intrinsic.panel_bound /path/to/H176 /tmp/new-name.json

All endpoint sums for a real word of length L are multiplied by 130/L. At an
interior location the scaled sums are a convex combination of the six vertex
sums. Twice each scaled covariance then expands as the sum of K_ij with the
nonnegative product weights lambda_i * lambda_j, summing to one. The sign of
the centered query is fixed whenever all six vertex values are positive,
negative or zero. Otherwise its product with K_ij is at most |K_ij|. Hence
if every upper sum B_ij is negative, so is the signed z current, including
at boundaries. This certificate uses only the preserved transition observations.
"""
import argparse
import csv
from itertools import product
import json
import os
from pathlib import Path
import resource
import time

from . import panel_runs as runs

NAMES=('A','B','AA','AB','BA','BB')
PORT=25
WIDTH=4096
SCALE=130
CELLS={'full':[(0,0),(65,65),(130,0)], 'left':[(0,0),(65,65),(65,0)], 'right':[(65,0),(65,65),(130,0)]}

def load(root):
    # The independent H180 reader provides both initial states and the
    # increments from them, in its own order. Select the z column by name.
    summaries,queries,hashes = runs.load(root)
    assert runs.PORTS == (15,PORT)
    vectors = []
    for name in NAMES:
        values = summaries[runs.NAMES.index(name)].tolist()
        n = 240 if len(name) == 1 else 48
        vectors.append([n,values[WIDTH+1],*values[:WIDTH],*values[2*WIDTH+2:]])
    hashes["reader"] = runs.digest(Path(runs.__file__))
    return vectors,queries.tolist(),hashes


def weights(S,a,r,t,first,last):
    sa,sb=int(first=='A'),int(first=='B')
    ea,eb=int(last=='A'),int(last=='B')
    d=eb-sb
    w=(t*sa,t*sb,a-r-t*ea,r,r-d*t,S-a-r-t*sb)
    # This enclosing domain admits some negative edge counts at its vertices.
    # Do not clip them or discard them.
    assert sum(w)==S
    return w

def verify_weights():
    for L in range(1,13):
        for letters in product('AB',repeat=L):
            word=''.join(letters)
            counts=(int(word[0]=='A'),int(word[0]=='B'))+tuple(
                sum(word[i:i+2]==edge for i in range(L-1)) for edge in NAMES[2:])
            assert weights(L,word.count('A'),word.count('AB'),1,word[0],word[-1])==counts

def vertex(vec,first,last,a,r,t):
    w=weights(SCALE,a,r,t,first,last)
    v=[sum(l*y for l,y in zip(w,column,strict=True)) for column in zip(*vec,strict=True)]
    assert v[0]==48*SCALE+192*t
    return v[0],v[1],v[2:2+WIDTH],v[2+WIDTH:]

def signs(vertices,q):
    sign=[]
    for j in range(WIDTH):
        y=[n*q[j]-x[j] for n,z,x,p in vertices]
        lo,hi=min(y),max(y)
        s=1 if lo>0 else -1 if hi<0 else 0 if lo==hi==0 else None
        sign.append(s)
    return sign

def pair(i,j):
    n,z,x,p=i
    m,w,y,r=j
    return [n*r[k]+m*p[k]-z*y[k]-w*x[k] for k in range(WIDTH)]

def direct_bound(k,sign):
    fixed=0
    unknown=0
    for j in range(WIDTH):
        s=sign[j]
        if s is None:
            unknown+=abs(k[j])
        else:
            fixed+=s*k[j]
    return fixed,unknown

def cell(vec,queries,first,last,region):
    points=[(a,r,t) for t in (0,2) for a,r in CELLS[region]]
    vertices=[vertex(vec,first,last,*v) for v in points]
    masks=[signs(vertices,q) for q in queries]
    parts=[dict(positive=s.count(1),negative=s.count(-1),zero=s.count(0),unknown=s.count(None)) for s in masks]
    rows=[]
    for i,j in product(range(6),repeat=2):
        k=pair(vertices[i],vertices[j])
        if i==j:
            n,z,x,p=vertices[i]
            assert all(b==2*(n*pp-z*xx) for b,pp,xx in zip(k,p,x,strict=True))
        for task,sign in enumerate(masks,50):
            fixed,unknown=direct_bound(k,sign)
            rows.append(dict(region=region,start=first,end=last,task=task,i=i,j=j,
                             fixed=fixed,uncertain=unknown,upper=fixed+unknown))
    bounds={(r['task'],r['i'],r['j']):r['upper'] for r in rows}
    assert all(bounds[q,i,j]==bounds[q,j,i] for q,i,j in bounds)
    return rows,parts

def describe(rows):
    maximum=max(r['upper'] for r in rows)
    per_task={t:max(r['upper'] for r in rows if r['task']==t) for t in range(50,62)}
    return dict(pairs=len(rows),nonnegative=sum(r['upper']>=0 for r in rows),
                maximum=maximum,worst=[r for r in rows if r['upper']==maximum],by_task=per_task,
                worst_copy=max((r for r in rows if r['task']%2==0),key=lambda r:r['upper']))

def main():
    if not __debug__ or os.environ.get('OPENBLAS_NUM_THREADS')!='1':
        raise SystemExit('Enable assertions and set OPENBLAS_NUM_THREADS=1')
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    root,out=args.archive.resolve(),args.output.resolve()
    csvpath=out.with_suffix('.csv')
    assert out.suffix=='.json' and not csvpath.resolve().is_relative_to(root) and not out.is_relative_to(root)
    assert not out.exists() and not csvpath.exists()
    start=time.monotonic()
    verify_weights()
    vec,q,hashes=load(root)
    rows=[]
    parts={}
    for region in CELLS:
        for first,last in product('AB',repeat=2):
            r,parts[region+first+last]=cell(vec,q,first,last,region)
            rows.extend(r)
    result=dict(source=runs.digest(Path(__file__)),protocol='H181 independent integer certificate',inputs=hashes,
                scale=SCALE,ordered_pairs=True,vertices={r:[(a,b,t) for t in (0,2) for a,b in v]
                                                       for r,v in CELLS.items()},sign_counts=parts)
    for name in ('full','split'):
        sample=[r for r in rows if (name=='full')==(r['region']=='full')]
        report=describe(sample)
        result[name]=report
        print(name,report,flush=True)
    with out.open('x') as stream:
        json.dump(result,stream,indent=2)
        stream.write('\n')
    with csvpath.open('x') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print('Elapsed',time.monotonic()-start,'s, peak',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'KiB')
if __name__=='__main__':
    main()
