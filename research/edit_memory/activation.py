"""Candidate competition over question traces. The bank does not receive answer strings."""

from collections import Counter
from difflib import SequenceMatcher
from functools import lru_cache

import numpy as np
from passage_memory import corpus as c
from . import encoding as enc


DOT = enc.SCALE**2


def overlap(a, b):
    common = sum((a & b).values())
    left, right = sum(a.values()), sum(b.values())
    return common / max(1, left), common / max(1, right), 2 * common / max(1, left + right)


@lru_cache(maxsize=16384)
def surface(k):
    tokens = tuple(enc.WORD.findall(k))
    framed = " " + k + " "
    return tokens, Counter(tokens), Counter(framed[i : i + 3] for i in range(len(framed) - 2))


def packet(q, k, top, neighbor, best, rival):
    x, a, char_q = surface(q)
    y, b, char_k = surface(k)
    words = overlap(a, b)
    chars = overlap(char_q, char_k)

    def digits(t):
        return tuple(v for v in t if any(ch.isdigit() for ch in v))

    numbers = digits(x), digits(y)
    common = SequenceMatcher(None, x, y, autojunk=False).ratio()
    ab = overlap(Counter(zip(x, x[1:])), Counter(zip(y, y[1:])))[2]
    length = min(len(q), len(k)) / max(len(q), len(k))
    semantic = max(0.0, top)
    values = [
        1,
        semantic,
        semantic**2,
        semantic**4,
        top - neighbor,
        4 * (top - neighbor),
        best,
        best - rival,
        4 * (best - rival),
        *words,
        *chars,
        common,
        ab,
        length,
        (len(x) - len(y)) / max(1, len(x)),
        (len(y) - len(x)) / max(1, len(y)),
        x[0] == y[0],
        x[-1] == y[-1],
        len(x) == len(y),
        numbers[0] != numbers[1],
        min(words[:2]),
        max(words[:2]),
        abs(words[0] - words[1]),
        semantic * length,
        semantic * words[2],
        semantic * chars[2],
        semantic * (1 - length),
        top < neighbor,
        neighbor,
        rival,
    ]
    return [int(round(max(0.0, min(1.0, float(v))) * 256)) for v in values]


class Bank:
    def __init__(self, questions, vectors):
        self.keys = list(questions)
        self.slots = {k: i for i, k in enumerate(self.keys)}
        c.check(
            len(self.keys) == len(self.slots) == len(vectors) > 0
            and all(enc.key(k) == k for k in self.keys),
            "Unklare Speicheradressen.",
        )
        enc.valid(vectors)
        # Lexical order makes ties independent of the order of lessons.
        order = sorted(range(len(self.keys)), key=self.keys.__getitem__)
        self.addresses = np.asarray(order, dtype=np.int64)
        self.matrix = vectors[order].astype(np.float64)

    def candidates(self, q, dots):
        n = len(dots)
        count = min(n, 8)
        cutoff = np.partition(dots, n - count)[n - count]
        indices = np.flatnonzero(dots >= cutoff)
        indices = indices[np.argsort(-dots[indices], kind="stable")[:count]]
        sem = int(self.addresses[indices[0]])
        raw = int(dots[indices[0]])
        query = surface(q)[2]
        pool = []
        for i in indices:
            idx = int(self.addresses[i])
            k = self.keys[idx]
            score = float(dots[i]) / DOT
            mixed = 0.75 * score + 0.25 * overlap(query, surface(k)[2])[2]
            pool.append((mixed, score, k, idx))
        pool.sort(key=lambda t: (-t[0], -t[1], t[2]))
        best, top, k, idx = pool[0]
        rival = pool[1][0] if n > 1 else 0.0
        neighbor = max((v[1] for v in pool[1:]), default=0.0)
        x = packet(q, k, top, neighbor, best, rival)
        return dict(
            exact=self.slots.get(q), semantic=sem, cos=raw, hybrid=idx, mixed=round(DOT * best), x=x
        )

    def retrieve(self, queries, vectors):
        enc.valid(vectors)
        c.check(len(queries) == len(vectors), "Falsche Vektorzahl.")
        results = []
        for i in range(0, len(vectors), 64):
            # All sums of these integer products are exactly representable in binary64.
            dots = vectors[i : i + 64].astype(np.float64) @ self.matrix.T
            for q, row in zip(queries[i : i + 64], dots, strict=True):
                results.append(self.candidates(q, row))
        return results
