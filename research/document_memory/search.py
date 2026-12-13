"""Coarse access using four views of every source. Ties use content hashes."""
from collections import Counter, defaultdict
from math import log1p

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from passage_memory import corpus as c

VIEWS = ("bm25","character","global","window")
LIMIT = 8


def terms(text):
    return [word.casefold() for word,_,_ in c.words(text) if word.isalnum()]


def unit(x):
    return x/np.linalg.norm(x,axis=-1,keepdims=True).clip(min=1e-12)


def summaries(vectors):
    x = vectors.astype(np.float64)
    starts = np.arange(0,len(x),24)
    prefix = np.vstack((np.zeros((1,x.shape[1])), np.cumsum(x,axis=0)))
    windows = prefix[np.minimum(starts+48,len(x))] - prefix[starts]
    return unit(prefix[-1]),unit(windows)


def rank(points):
    """Return the deterministic order and the largest common reciprocal score per tie."""
    c.check(points.ndim == 1 and len(points)>0 and np.isfinite(points).all(),"invalid scores")
    fixed = np.rint(points*1_000_000).astype(np.int64)
    order = np.argsort(-fixed, kind="stable")
    sorted_points = fixed[order]
    first = np.maximum.accumulate(np.where(np.diff(sorted_points,prepend=sorted_points[0])!=0,
                                          np.arange(len(order)), 0))
    values = np.zeros_like(fixed)
    values[order] = np.where(sorted_points>0,4096//(4+first),0)
    return order, values


class Bank:
    def __init__(self, texts, encode):
        self.encoder = encode
        self.texts = list(texts)
        self.hashes = [c.digest(t) for t in self.texts]
        c.check(len(self.texts)>0 and self.hashes == sorted(set(self.hashes)),
                "expected distinct sources, sorted by hash")
        counters = [Counter(terms(t)) for t in self.texts]
        lengths = np.array([sum(counts.values()) for counts in counters])
        length_factor = 1.2*(0.25+0.75*lengths/max(float(lengths.mean()),1.))
        postings = defaultdict(list)
        for i,counts in enumerate(counters):
            for term,frequency in counts.items():
                postings[term].append((i,(2.2*frequency)/(frequency+length_factor[i])))
        self.words = {}
        for term, matches in postings.items():
            idx, weights = zip(*matches)
            idf = log1p((len(texts)-len(matches)+0.5)/(len(matches)+0.5))
            self.words[term] = (np.array(idx),np.array(weights)*idf)
        self.vectorizer = TfidfVectorizer(analyzer="char_wb",ngram_range=(3,4),lowercase=False,
                                          sublinear_tf=True,dtype=np.float64)
        self.characters = self.vectorizer.fit_transform(t.casefold() for t in texts).T.tocsr()
        pooled,slices,starts = [],[],[0]
        for text in texts:
            p,w = summaries(encode(text))
            pooled.append(p)
            slices.append(w)
            starts.append(starts[-1]+len(w))
        self.starts = starts[:-1]
        self.means = np.vstack(pooled)
        self.windows = np.vstack(slices)

    def word_scores(self,q):
        scores = np.zeros(len(self.texts))
        for term in sorted(set(terms(q))):
            posting = self.words.get(term)
            if posting is not None:
                indices,contribution = posting
                scores[indices] += contribution
        return scores

    def candidates(self, questions, *, entire=False):
        results = []
        for start in range(0,len(questions),64):
            block = questions[start:start+64]
            vec = self.vectorizer.transform(q.casefold() for q in block)
            characters = (vec @ self.characters).toarray()
            means = np.vstack([unit(self.encoder(q).astype(np.float64).sum(0)) for q in block])
            global_scores = means @ self.means.T
            windows = np.maximum.reduceat(means @ self.windows.T, self.starts, axis=1)
            for i,question in enumerate(block):
                points = (self.word_scores(question),characters[i],global_scores[i],windows[i])
                joint = np.zeros(len(self.texts),dtype=np.int64)
                views = {}
                for name,signal in zip(VIEWS,points,strict=True):
                    order,values = rank(signal)
                    joint += values
                    views[name] = order[:LIMIT].tolist()
                order = np.argsort(-joint, kind="stable")
                if not entire:
                    order = order[:LIMIT+1]
                results.append(dict(query=c.digest(question),views=views,order=order.tolist(),
                                    coarse=joint[order].tolist()))
        return results
