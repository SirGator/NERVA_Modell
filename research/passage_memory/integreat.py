"""German answerability labels only. No target sentence indices enter the network."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time
import numpy as np

from . import corpus as c, encode

DIGEST = "709f3ef5ca449c5f43abf2e413fcbb946f3c3356f136bffb53251f5f27d7b3ca"


def clean(text):
    return " ".join(text.split()).casefold()


def group_ids(items):
    parent = list(range(len(items)))
    def root(i):
        while parent[i]!=i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i,r in enumerate(items):
        for key in [("page",r["city"],r["pageId"]),("text",clean(r["context"])),
                    ("question",clean(r["question"]))]:
            j = seen.setdefault(key,i)
            parent[root(i)] = root(j)
    first = {}
    for i,r in enumerate(items):
        group = root(i)
        first[group] = min(r["id"],first.get(group,r["id"]))
    return [first[root(i)] for i in range(len(items))]


def grouped(items):
    return [int(c.digest(str(key))[:8],16)%5 for key in group_ids(items)]


def read(path):
    c.verify(path,DIGEST)
    items = [r for r in json.loads(path.read_bytes()) if r["language"]=="de"]
    c.check(len(items)==666 and len({r["id"] for r in items})==666,"invalid Integreat split")
    folds = grouped(items)
    return [(r["id"],c.Input(r["context"],r["question"]),bool(r["answers"]),g)
            for r,g in zip(items,folds,strict=True)]


def cache(source,representation,out):
    items = read(source)
    encoder = encode.Encoder(representation,threads=1)
    texts = dict.fromkeys(t for _,p,_,_ in items for t in (p.context,p.question))
    out.mkdir()
    t0 = time.perf_counter()
    for i,text in enumerate(texts,1):
        vector = encoder(text)
        with encode.cache(out,text).open("xb") as file:
            np.save(file,vector,allow_pickle=False)
        if i%100==0 or i==len(texts):
            print(i,len(texts),round(time.perf_counter()-t0,1),flush=True)
    print(Counter((fold,tag) for _,_,tag,fold in items))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source","representation","out"):
        p.add_argument(name,type=Path)
    args = p.parse_args()
    cache(args.source,args.representation,args.out)
