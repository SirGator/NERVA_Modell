"""An extra frozen representation. Repeat the question in each overlapping text window."""
import argparse
from hashlib import sha256
from pathlib import Path
import time

import numpy as np

from passage_memory import corpus as c, encode
from document_memory import corpus as docs


QUESTION = 60
LENGTH = 128
OVERLAP = 32


def address(p):
    return sha256((c.digest(p.question)+c.digest(p.context)).encode("ascii")).hexdigest()


def aggregate(text, offsets, values):
    words = c.words(text)
    result = np.zeros((len(words),384),dtype=np.float32)
    first = 0
    for i,(_,a,b) in enumerate(words):
        while first < len(offsets) and offsets[first][1] <= a:
            first += 1
        end = first
        while end < len(offsets) and offsets[end][0] < b:
            end += 1
        if end > first:
            result[i] = values[first:end].mean(0)
    result /= np.maximum(1e-8,np.linalg.norm(result,axis=1,keepdims=True))
    c.check(np.isfinite(result).all(),"nonfinite word vector")
    return result.astype(np.float16)


def windows(n, qlen):
    width = LENGTH-4-qlen
    c.check(n > 0 and 0 < qlen <= QUESTION and width > OVERLAP, "invalid paired text")
    for first in range(0,n,width-OVERLAP):
        last = min(first+width,n)
        yield first,last
        if last == n:
            break


def paired(encoder, prompt):
    tokenize = encoder.tokenizer.encode
    q = tokenize(prompt.question,add_special_tokens=False)
    t = tokenize(prompt.context,add_special_tokens=False)
    qids, ids = q.ids, t.ids
    n,m = len(ids),len(qids)
    prefix = [encoder.bos,*qids,encoder.eos,encoder.eos]
    values = np.zeros((n,384),dtype=np.float32)
    counts = np.zeros((n,1),dtype=np.float32)
    query = np.zeros((m,384),dtype=np.float32)
    steps = 0
    for first,last in windows(n,m):
        x = np.asarray([[*prefix,*ids[first:last],encoder.eos]],dtype=np.int64)
        res, = encoder.session.run(None,dict(input_ids=x,attention_mask=np.ones_like(x),
                                             token_type_ids=np.zeros_like(x)))
        values[first:last] += res[0,len(prefix):-1]
        counts[first:last] += 1
        query += res[0,1:1+m]
        steps += 1
    c.check(counts.min() >= 1,"incomplete text")
    return np.vstack((aggregate(prompt.context,t.offsets,values/counts),
                      aggregate(prompt.question,q.offsets,query/steps)))


def split(matrix, ctx, query):
    n = len(ctx.keys)
    c.check(matrix.dtype == np.float16 and matrix.shape == (n+len(query.keys),384)
            and np.isfinite(matrix).all(),"invalid paired representation")
    return matrix[:n],matrix[n:]


def cached(folder):
    def load(prompt):
        return np.load(folder/(address(prompt)+".npy"),allow_pickle=False)
    return load


def prompts(base, data, kind):
    if kind in ("fit", "dev", "test"):
        return [v.prompt for v in c.read(base,kind)]
    return [c.Input(*pair) for pair in docs.read(data/"prompts.json")]


def prepare(base, data, kind, out, shard=0, parts=1):
    c.check(0 <= shard < parts, "invalid shard")
    all_pairs = {address(p):p for p in prompts(base,data,kind)}
    queries = list(all_pairs.values())[shard::parts]
    encoder = encode.Encoder(base/"representation",threads=2)
    start = time.perf_counter()
    for i,p in enumerate(queries,1):
        path = out/(address(p)+".npy")
        if path.is_file():
            known = np.load(path,allow_pickle=False)
            c.check(known.shape == (len(c.words(p.context))+len(c.words(p.question)),384)
                    and known.dtype == np.float16 and np.isfinite(known).all(), "bad cache")
        else:
            matrix = paired(encoder,p)
            tmp = path.with_suffix(".part")
            with tmp.open("wb") as file:
                np.save(file,matrix,allow_pickle=False)
            tmp.replace(path)
        if i%200 == 0 or i == len(queries):
            print(kind,i,len(queries),round(time.perf_counter()-start,1),flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base","data","out"):
        p.add_argument(name,type=Path)
    p.add_argument("kind",choices=("fit","dev","test","mlqa"))
    p.add_argument("--shard",type=int,default=0)
    p.add_argument("--parts",type=int,default=1)
    prepare(**vars(p.parse_args()))
