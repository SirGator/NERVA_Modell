"""Cross-check H179 using only H176 checkpoint differences, RGB setup images and Python ints.

Run with OPENBLAS_NUM_THREADS=1 nice -n 15 python -B -m intrinsic.panel_certificate H176 setup-H179/repetition.json
No studied code, network, guest access, training journal or H176 test records required.
"""
import json
import sys
import struct
from hashlib import sha256
from pathlib import Path
from math import isqrt
from collections import Counter
from itertools import groupby, product

import numpy as np
from PIL import Image


def verify(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open('rb') as f:
        h = sha256()
        while data := f.read(1048576):
            h.update(data)
        return h.hexdigest()


def query(path):
    with Image.open(path) as im:
        verify(im.mode == 'RGB' and im.size == (1280,800), 'frame dimensions')
        verify(sha256(b'1280,800:' + im.tobytes()).hexdigest() == path.stem, 'image hash')
        gray = (np.asarray(im)//5).sum(axis=2)
    dark = np.zeros((801,1281), dtype=np.uint8)
    dark[:-1,:-1] = gray < 72
    # Compute each 2x2 code directly and shift the array along each axis.
    codes = dark[0:800,:1280] + dark[0:800,1:]*2 + dark[1:,:1280]*4 + dark[1:,1:]*8
    values = []
    for row in (codes, codes.T):
        for d in (4,8,16,24,32,48,64,96):
            coords = row[:,:-d]*16 + row[:,d:]
            values.extend(min(255,isqrt(16*m)) for m in np.bincount(coords.ravel(),minlength=256).tolist())
    verify(len(values) == 4096, 'contact count')
    return values


def inputs(root, record):
    train = json.loads((root/'train/meta.json').read_text())
    setup = json.loads((root/'setup/meta.json').read_text())
    verify(train.get('completed') and setup.get('completed'), 'incomplete recording')
    verify(train['protocol'] == setup['protocol'] == 'H176', 'protocol')
    verify(record['training'] == digest(root/'train/meta.json') and
           record['setup'] == train['setup'] == digest(root/'setup/meta.json'), 'recording digests')
    verify(len(train["runs"])==6 and len({run["before"] for run in train["runs"][:2]})==1, "common origin")
    saved = {}
    for run in train['runs']:
        arm = run['arm']
        path = root/'train/states'/f'{arm}-0.nvm'
        verify(run['count'] == 48 and run['after'] == digest(path), 'trained state')
        if len(arm)==2:
            verify(run['old'] == f'train/states/{arm[0]}-0.nvm' and
                   run['before'] == saved[arm[0]][0], 'origin')
        with path.open('rb') as f:
            magic,n = struct.unpack('<8sI', f.read(12))
            verify(magic == b'NV156P01' and 0 < n < 32*2**20, 'header')
            header = json.loads(f.read(n))
        d = header['dendrite']
        verify(d['n'] == 192+48*len(arm) and len(d['sxz']) == 4096*29, 'counters')
        saved[arm] = run['after'],d,sha256(bytes(header['reentry']['last'])).hexdigest()
    verify(sorted(saved) == ['A','AA','AB','B','BA','BB'], 'courses')
    for arm in ('AA','BB','AB','BA'):
        verify(saved[arm][2] == saved[arm[-1]][2], 'cycle screen')
    views = {e['index']:query(root/'setup/frames'/(e['image']+'.png')) for e in setup['entries'] if e['index']>=50}
    verify(sorted(views)==list(range(50,62)), 'setup tasks')
    return {a:s[1] for a,s in saved.items()},views


def row_check(item, saved, q):
    arm, offset = item['arm'],item['offset']
    p = {'p':15,'z':25}[item['cue']]
    d = saved[arm[:offset]]
    # Every repeating pair adds both continuations. For AA and BB that means the same increment twice.
    def cycle(key,j):
        return sum(saved[a][key][j]-saved[a[0]][key][j] for a in (arm,arm[::-1]))
    z0, z1 = d['sz'][p], cycle('sz',p)
    n0 = d['n']
    bins = Counter((d['sx'][i],cycle('sx',i),d['sxz'][4096*p+i],cycle('sxz',4096*p+i),v)
                   for i,v in enumerate(q))
    # Equal contact tuples are counted with multiplicity, even if they make zero contribution.
    packed = [(*key,mult) for key,mult in bins.items()]
    start = item['certificate']['start']
    verify(type(start) == int and start>=0, 'bad certificate start')
    for x,u,_,_,v,_ in packed:
        gradient = 96*v-u
        at = (n0+96*start)*v-(x+start*u)
        verify(gradient == 0 or gradient*at > 0, 'unstable tail input')
    drange, signsets, decisions, runs = [], [], [], []
    previous = None
    for t in range(start+3):
        n = n0+96*t
        z = z0+z1*t
        signs = bytearray()
        total = 0
        for x,u,b,c,v,mult in packed:
            X = x+u*t
            P = b+c*t
            Y = n*v-X
            s = (Y>0)-(Y<0)
            signs.append(1+s)
            total += mult * (n*P-X*z)*s
        if signs != previous:
            signsets.append(t)
            previous = signs
        if t==0:
            verify(total == item['initial'], 'initial mismatch')
        if t>=start:
            drange.append(total)
        if t<=start:
            slow = total>=0
            if not decisions or slow != decisions[-1]:
                runs.append([t,slow])
            decisions.append(slow)
    verify(signsets[-1] == item['stable_inputs'] and len(signsets)==item['cuts'], 'sign partition')
    verify(runs == item['runs'], 'different decisions')
    # Derive the three coefficients by finite differences at t=0,1,2 relative to start.
    d0,d1,d2 = drange
    a,rem = divmod(d2-2*d1+d0,2)
    b = d1-d0-a
    verify(rem==0 and [a,b,d0] == item['certificate']['abc'], 'tail polynomial')
    if decisions[-1]:
        verify(a>=0 and b>=0 and d0>=0,'slow tail sign')
    else:
        verify(a<=0 and b<=0 and d0<0,'fast tail sign')
    return decisions


def joint(cases):
    final = max(len(d) for t,d in cases)
    hits = [all(d[min(k,len(d)-1)] == (t%2==0) for t,d in cases) for k in range(final)]
    spans = []
    for match, group in groupby(enumerate(hits), key=lambda x:x[1]):
        if match:
            times = [k for k,_ in group]
            spans.append([times[0],None if times[-1]==final-1 else times[-1]+1])
    return spans


def main(root,file):
    r = json.loads(file.read_text())
    verify(r['protocol']=='H179', 'wrong result')
    saved,views = inputs(root,r)
    expected = list(product(('AA','AB','BB','BA'),(1,2),range(50,62),'pz'))
    decisions = {}
    extrema = Counter(item['certificate']['start'] for item in r['rows'])
    print('certificate starts',sorted(extrema.items()),flush=True)
    for item in r['rows']:
        key = tuple(item[k] for k in ('arm','offset','task','cue'))
        verify(key in expected and key not in decisions,'coverage')
        decisions[key] = row_check(item,saved,views[item['task']])
    verify(len(decisions)==len(expected)==192,'row count')
    seen = set()
    nonempty = Counter()
    for g in r['groups']:
        a,o,t = g['arm'],g['offset'],g['base']
        verify((a,o,t) not in seen and t in (50,54,58), 'group')
        seen.add((a,o,t))
        for label in ('p','z','both'):
            cues = 'pz' if label=='both' else label
            tests = [(i,decisions[a,o,i,c]) for i in range(t,t+4) for c in cues]
            verify(joint(tests)==g[label],'group mismatch')
            nonempty[label] += bool(g[label])
    verify(len(seen)==24,'group count')
    print(json.dumps(dict(digest=digest(file),rows=len(decisions),tails=len(extrema) and sum(extrema.values()),
          prefix_inclusive=sum(map(len,decisions.values())),currents=sum(len(d)+2 for d in decisions.values()),
          largest_start=max(extrema),contacts=192*4096,switches=sum(len(item['runs'])-1 for item in r['rows']),
          groups=len(seen),spans=3*len(seen),nonempty=dict(nonempty))))
if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
