"""Character and ordered word overlaps. Per sentence, no reference-dependent truncation."""

from collections import Counter
import unicodedata
from .corpus import words


def ngrams(seq, n):
    return Counter(seq[i : i + n] for i in range(len(seq) - n + 1))


def chrf(candidate, reference):
    a, b = ["".join(unicodedata.normalize("NFC", s).split()) for s in (candidate, reference)]
    if not a or not b:
        return 0.0
    p = r = 0.0
    for n in range(1, min(6, len(a), len(b)) + 1):
        common = (ngrams(a, n) & ngrams(b, n)).total()
        p += common / (len(a) - n + 1)
        r += common / (len(b) - n + 1)
    if not p or not r:
        return 0.0
    return (5 * p * r / (4 * p + r)) / min(6, len(a), len(b))


def lcs(a, b):
    v = [0] * (len(b) + 1)
    for x in a:
        prev = v
        v = [0]
        for j, y in enumerate(b):
            v.append(prev[j] + 1 if x == y else max(v[-1], prev[j + 1]))
    return v[-1]


def score(candidate, reference):
    a, b = words(candidate), words(reference)
    return dict(
        chrf=chrf(candidate, reference),
        ordered=2 * lcs(a, b) / max(1, len(a) + len(b)),
        exact=int(a == b),
        string=int(candidate == reference),
    )
