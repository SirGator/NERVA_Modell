"""Surface features and learned inputs. Only the training split defines word statistics."""
from bisect import bisect_left, bisect_right
from collections import Counter
import math
from pathlib import Path
from zlib import crc32

import numpy as np
import torch

from . import corpus as c, encode

SHAPE = 13
PAIR = 8
AFFIX = 2048


def lexicon(rows):
    counts = Counter()
    seen = set()
    for r in rows:
        for text in (r.prompt.context,r.prompt.question):
            if text not in seen:
                counts.update(w.casefold() for w,_,_ in c.words(text))
                seen.add(text)
    return {w:[i+2,n] for i,(w,n) in enumerate(counts.most_common(10000)) if n>=4}


def affix(s):
    return crc32(s.encode("utf-8"))%AFFIX+1


class Sequence:
    def __init__(self,text,lex,encoder=None):
        tokens = c.words(text)
        c.check(len(tokens)>0,"no readable text")
        self.starts = [a for _,a,_ in tokens]
        self.ends = [b for _,_,b in tokens]
        self.keys = [word.casefold() for word,_,_ in tokens]
        self.text = text
        ids, shape = [],[]
        self.rare = []
        self.triples = []
        for j,(word,start,stop) in enumerate(tokens):
            w = self.keys[j]
            i,n = lex.get(w,(1,1))
            ids.append([i,affix(w[:4]),affix(w[-3:])])
            freq = math.log1p(n)/11.
            self.rare.append(1-freq)
            left = text[self.ends[j-1] if j else 0:start]
            right = text[stop:self.starts[j+1] if j+1<len(tokens) else len(text)]
            shape.append([word[:1].isupper(),word.isupper(),word.isdigit(),word.isalpha(),
                          min(len(w),20)/20.,freq,not left,not right,"\n" in left,
                          "\n" in right,j/len(tokens),j==0,j+1==len(tokens)])
            self.triples.append({w[k:k+3] for k in range(len(w)-2)})
        self.ids = torch.tensor(ids)
        self.shape = torch.tensor(shape,dtype=torch.float32)
        self.vectors = None
        if encoder is not None:
            v = encoder(text)
            c.check(v.shape==(len(tokens),384) and v.dtype==np.float16 and np.isfinite(v).all(),
                    "bad embedding")
            self.vectors = torch.from_numpy(v)

    def cut(self,i,j):
        c.check(type(i) is int and type(j) is int and 0<=i<=j<len(self.keys),"invalid answer boundaries")
        return self.text[self.starts[i]:self.ends[j]]

    def label(self,annotation):
        answer,start = annotation
        stop = start+len(answer)
        c.check(start>=0 and self.text[start:stop]==answer,"unmatched reference offset")
        low = bisect_right(self.ends,start)
        high = bisect_left(self.starts,stop)-1
        c.check(0<=low<=high<len(self.keys),"empty label")
        return low,high


def alignment(ctx,query):
    common = set(query.keys)
    prefix = {w[:4] for w in common if len(w)>=4}
    triples = set().union(*query.triples)
    others = Counter(ctx.keys)
    rows = []
    for i,w in enumerate(ctx.keys):
        overlap = len(triples & ctx.triples[i])/max(len(ctx.triples[i]),1)
        same = w in common
        rows.append((same,len(w)>=4 and w[:4] in prefix,overlap,
                     min(others[w]-1,5)/5.,ctx.rare[i]*same,ctx.rare[i]*overlap))
    matrix = np.asarray(rows,dtype=np.float32)
    weights = matrix[:,4]
    sums = np.cumsum(np.r_[0.,weights],dtype=np.float64)
    positions = np.arange(len(weights))
    def density(r):
        total = sums[np.minimum(positions+r+1,len(weights))]-sums[np.maximum(positions-r,0)]
        return total/(r+1)**.5
    return torch.from_numpy(np.column_stack((matrix,density(5),density(18))).astype(np.float32))


class Inputs:
    def __init__(self,lex,encoder=None):
        self.lex = lex
        self.encoder = encoder
        self.memo = {}

    def text(self,s):
        if s not in self.memo:
            self.memo[s] = Sequence(s,self.lex,self.encoder)
        return self.memo[s]

    def pair(self,prompt):
        ctx,question = self.text(prompt.context), self.text(prompt.question)
        return ctx,question,alignment(ctx,question)


def cached(folder):
    base = Path(folder)
    return lambda text: np.load(encode.cache(base,text),allow_pickle=False)


def batch(items,semantic):
    pad = torch.nn.utils.rnn.pad_sequence
    def stack(seqs):
        word_ids = pad([s.ids for s in seqs],batch_first=True)
        surface = pad([s.shape for s in seqs],batch_first=True)
        if semantic:
            dense = pad([s.vectors for s in seqs],batch_first=True).float()
        else:
            dense = None
        return word_ids,surface,dense
    ctx,q,cues = zip(*items,strict=True)
    return stack(ctx),stack(q),pad(cues,batch_first=True)
