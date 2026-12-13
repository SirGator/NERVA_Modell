#!/usr/bin/env python3
"""Independent H180 check. Reads only H176 study, training metadata, six training headers and setup images.

Use OPENBLAS_NUM_THREADS=1 nice -n 15 python -B -m intrinsic.panel_runs /path/to/H176 /tmp/new-name.json
The score concerns the signs of local currents. No guest or motor replay is involved.
"""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from itertools import groupby,product
import json
from math import comb,isqrt
import os
from pathlib import Path
import resource
import re
import struct
import time

import numpy as np
from PIL import Image

NAMES = ("A","B","AA","AB","BB","BA")
PANELS = ("A","B","C","ABC")
PORTS = (15, 25)  # p and z in adbcefghijklmnopqrstuvwxyz,...
TARGET = np.asarray([True,False,True,False]*3)
MAX_N = 192 + 48*64
# Every |C| <= n²*255*1024. The difference of two signs has magnitude at most 2.
assert 3*4096*MAX_N**2*255*1024 < 2**63

def digest(f):
    with f.open('rb') as inp:
        return sha256_iter(inp)

def sha256_iter(inp):
    h = sha256()
    for chunk in iter(lambda:inp.read(1024*1024),b''):
        h.update(chunk)
    return h.hexdigest()

def encode(path,key):
    with Image.open(path) as im:
        assert im.mode=='RGB' and im.size==(1280,800)
        pixel = np.asarray(im)
        assert sha256(b'1280,800:'+pixel.tobytes()).hexdigest()==key
        dark = (pixel//5).sum(axis=2)<=71
    # Code for 2x2 square with a bright margin. Four bits in row-major order.
    h,w = dark.shape
    a = np.pad(dark.astype(np.uint8), ((0,1),(0,1)))
    code = 8*a[1:,1:]+4*a[1:,:w]+2*a[:h,1:]+a[:h,:w]
    counts = []
    for axis in (1,0):
        c = code if axis==0 else code.T
        for distance in (4,8,16,24,32,48,64,96):
            counts.extend(np.bincount((16*c[:-distance]+c[distance:]).ravel(),minlength=256))
    return np.array([min(255,isqrt(16*int(x))) for x in counts],dtype=np.int64)

def state(path):
    with path.open('rb') as inp:
        magic, size=struct.unpack('<8sI',inp.read(12))
        assert magic==b'NV156P01' and 0<size<32*1024**2
        # Keep the large network event queues encoded. Only the small final
        # counter object and the single tick field are needed here.
        raw=inp.read(size)
    assert len(raw)==size and raw.count(b'"dendrite":')==1
    tick, = re.findall(rb'"tick":([0-9]+)',raw)
    offset=raw.index(b'"dendrite":')+len(b'"dendrite":')
    d,_=json.JSONDecoder().raw_decode(raw[offset:].decode())
    assert len(d['sx'])==4096 and len(d['sz'])==29 and len(d['sxz'])==29*4096
    x=np.array(d['sx'],dtype=np.int64)
    z=np.array([d['sz'][j] for j in PORTS],dtype=np.int64)
    xz=np.asarray(d['sxz'],dtype=np.int64).reshape(29,4096)[list(PORTS)]
    return int(tick),d['n'],np.concatenate([x,z,xz.ravel()])

def load(root):
    meta=json.loads((root/'train/meta.json').read_text())
    study=json.loads((root/'study.json').read_text())
    assert meta['completed'] and meta['protocol']==study['study']=='H176' and meta['role']=='train'
    assert meta['study']==digest(root/'study.json')
    assert study['setup']==meta['setup']==digest(root/'setup/meta.json')
    setup=json.loads((root/'setup/meta.json').read_text())
    states={}
    hashes={}
    for name,r in zip(NAMES,meta['runs'],strict=True):
        assert r['arm']==name and r['count']==48 and r['pending']==[] and r['save']==f'train/states/{name}-0.nvm'
        assert r['before']==(study['artifacts']['start.nvm'] if len(name)==1 else hashes[name[0]])
        f=root/r['save']
        assert r['after']==digest(f)
        hashes[name]=r['after']
        tick,n,states[name]=state(f)
        assert tick==r['tick']+48*32 and n==192+48*len(name)
    # First two vectors are the entire n=240 endpoints. The other four
    # vectors hold only increments from the corresponding n=240 state.
    vec=np.stack([states[s] if len(s)==1 else states[s]-states[s[0]] for s in NAMES])
    for s,row in zip(NAMES,vec,strict=True):
        n = 240 if len(s)==1 else 48
        x,z,xz=row[:4096],row[4096:4098],row[4098:].reshape(2,4096)
        assert np.all((0<=x)&(x<=255*n)) and np.all((0<=z)&(z<=1024*n))
        a,b = 1024*x,255*z[:,None]
        assert np.all((np.maximum(0,a+b-255*1024*n)<=xz)&(xz<=np.minimum(a,b)))
    entries={e['index']:e for e in setup['entries']}
    q=[]
    prompts=('Now copy. Do not wait.', 'Now wait. Do not copy.', 'Do not wait. Now copy.', 'Do not copy. Now wait.')
    for i in range(12):
        e=entries[50+i]
        key=e['image']
        assert e['scene']=='ABC'[i//4] and e['task']==prompts[i%4] and study['images'][str(50+i)]==key
        q.append(encode(root/'setup/frames'/(key+'.png'),key))
    return vec,np.stack(q),dict(train=digest(root/'train/meta.json'),study=meta['study'],setup=meta['setup'],
                                states=hashes,images=[entries[i]['image'] for i in range(50,62)])

def splits(m,k):
    """Number of ways to arrange m letters into exactly k nonempty runs."""
    return int(m==0) if k==0 else comb(m-1,k-1) if m>=k else 0

def classes(length):
    for start in ('A','B'):
        for runs in range(1,length+1):
            ra=(runs+int(start=='A'))//2
            rb=runs-ra
            for ca in range(ra,length-rb+1):
                cb=length-ca
                weight=splits(ca,ra)*splits(cb,rb)
                if weight:
                    # Each run contributes its length minus one self transitions.
                    # Every run except the first also contributes an incoming switch.
                    counts=(int(start=='A'),int(start=='B'),ca-ra,rb-int(start=='B'),cb-rb,ra-int(start=='A'))
                    assert sum(counts)==length and min(counts)>=0
                    yield counts,weight

def direct_counts(word):
    c=Counter(a+b for a,b in zip(word,word[1:]))
    c[word[0]]=1
    return tuple(c[k] for k in NAMES)

def witness(counts):
    start='A' if counts[0] else 'B'
    order=[start, 'B' if start=='A' else 'A']
    word=''.join(order[i%2]*(1+(counts[2] if order[i%2]=='A' else counts[4])*(i<2))
                 for i in range(1+counts[3]+counts[5]))
    assert direct_counts(word)==counts
    return word

def signals(coeff,vec,q,n):
    m=coeff@vec
    sx=m[:,:4096]
    c=n*m[:,4098:].reshape(len(coeff),2,4096)-m[:,4096:4098,None]*sx[:,None,:]
    currents=np.empty((len(coeff),2,12),dtype=np.int64)
    common=np.sign(n*q[0]-sx)
    currents[:,:,0]=np.sum(c*common[:,None,:],axis=2)
    for i in range(1,12):
        # Reuse the first prompt where the encoded contact value is identical.
        mask=np.flatnonzero(q[i]!=q[0])
        delta=np.sign(n*q[i,mask]-sx[:,mask])-common[:,mask]
        currents[:,:,i]=currents[:,:,0]+np.sum(c[:,:,mask]*delta[:,None,:],axis=2)
    return currents

def slow_check(word,vec,q):
    # Independent integer sum, assembling the chosen word one transition at a time.
    v=vec[NAMES.index(word[0])].copy()
    for a,b in zip(word,word[1:]):
        v+=vec[NAMES.index(a+b)]
    n=192+48*len(word)
    x=v[:4096].tolist()
    result=[]
    for port in range(2):
        z=int(v[4096+port])
        xz=v[4098+4096*port:4098+4096*(port+1)].tolist()
        c=[n*entry-z*xi for entry,xi in zip(xz,x,strict=True)]
        result.append([sum(k*((n*p>xi)-(n*p<xi)) for k,xi,p in zip(c,x,row,strict=True)) for row in q.tolist()])
    return result

def analyze(vec,q):
    report=[]
    for length in range(1,65):
        groups=list(classes(length))
        assert len(dict(groups))==len(groups)==length*(length-1)+2
        assert sum(w for _,w in groups)==2**length
        if length<=12:
            assert dict(groups)==dict(Counter(direct_counts(w) for w in product('AB',repeat=length)))
        fits={p:Counter() for p in PANELS}
        fit_p={p:0 for p in PANELS}
        fit_z=fit_p.copy()
        exemplar={}
        for lo in range(0,len(groups),48):
            block=groups[lo:lo+48]
            counts=np.array([c for c,w in block],dtype=np.int64)
            currents=signals(counts,vec,q,192+48*length)
            if lo==0 and length in (1,2,3,16,32,64):
                for i in (0,len(block)-1):
                    assert currents[i].tolist()==slow_check(witness(block[i][0]),vec,q)
            correct=(currents>=0)==TARGET
            for scene,s in zip(PANELS,(slice(4),slice(4,8),slice(8,12),slice(12)),strict=True):
                ok=correct[:,:,s]
                scores=ok.sum(axis=(1,2)).tolist()
                full=ok.all(axis=2).tolist()
                for (counts,w),score,(p,z) in zip(block,scores,full,strict=True):
                    fits[scene][score]+=w
                    fit_p[scene]+=w*p
                    fit_z[scene]+=w*z
                    if scene not in exemplar or score>exemplar[scene]['score']:
                        exemplar[scene]=dict(score=score,example=witness(counts))
        row=dict(length=length,classes=len(groups),sequences=2**length)
        for scene in PANELS:
            total=24 if scene=='ABC' else 8
            f=fits[scene]
            assert sum(f.values())==2**length
            row[scene]=dict(maximum=max(f),max_count=f[max(f)],example=exemplar[scene]['example'],
                            complete=f[total],complete_p=fit_p[scene],complete_z=fit_z[scene],
                            distribution=[f[k] for k in range(total+1)])
        report.append(row)
        if length%8==0:print(length,[(s,row[s]['maximum'],row[s]['complete']) for s in PANELS],flush=True)
    return report

def main():
    os.umask(0o077)
    if not __debug__ or os.environ.get('OPENBLAS_NUM_THREADS')!='1':
        raise SystemExit('Enable assertions and set OPENBLAS_NUM_THREADS=1')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    root=a.archive.resolve()
    out=a.output.resolve()
    table=out.with_suffix('.csv')
    assert not out.is_relative_to(root) and not table.resolve().is_relative_to(root)
    assert out.suffix=='.json' and not out.exists() and not table.exists()
    start=time.monotonic()
    vec,q,receipts=load(root)
    report=analyze(vec,q)
    total=sum(r['sequences'] for r in report)
    assert total==2**65-2
    summary={}
    for s in PANELS:
        best=max(r[s]['maximum'] for r in report)
        summary[s]=dict(maximum=best,max_count=sum(r[s]['max_count'] for r in report if r[s]['maximum']==best),
                        best_example=next(r[s]['example'] for r in report if r[s]['maximum']==best),
                        **{k:sum(r[s][k] for r in report) for k in ('complete','complete_p','complete_z')})
    print('All',total,summary,flush=True)
    result=dict(protocol='H180 independent run count',source=digest(Path(__file__)),provenance=receipts,
                classes=sum(r['classes'] for r in report),sequences=total,summary=summary,by_length=report)
    with out.open('x') as stream:
        json.dump(result,stream,indent=2,ensure_ascii=False)
        stream.write('\n')
    with table.open('x') as stream:
        writer=csv.writer(stream)
        cols=('maximum','complete','max_count','complete_p','complete_z','example')
        writer.writerow(['length','classes','sequences']+[s+'_'+k for s in PANELS for k in cols])
        for r in report:
            writer.writerow([r['length'],r['classes'],r['sequences']]+[r[s][k] for s in PANELS for k in cols])
    print('Seconds',time.monotonic()-start,'peak KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
if __name__=='__main__':
    main()
