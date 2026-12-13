"""Stimulus association without class information, and comparisons for the second cue."""

from collections import Counter, defaultdict
from math import sqrt
import numpy as np
from allocation.corpus import words, draw
from allocation.features import features
from capability_lab.choice import call
from capability_lab.experiment import check

RULES = ("open", "words", "letters", "cosine", "bind", "scramble", "combined")


def shifted(items, seed):
    seq = sorted(range(len(items)), key=lambda i: draw(items[i].group, seed))
    targets = [None] * len(items)
    for i, j in zip(seq, seq[1:] + seq[:1], strict=True):
        targets[i] = j
    check(all(i != j for i, j in enumerate(targets)), "identity")
    return targets


def letters(text):
    return {f for f in features(text, "C") if f.startswith("C")}


def dice(x, y):
    return 2 * len(x & y) / max(1, len(x) + len(y))


def nearest(items):
    groups = [letters(q.text) for q in items]
    index = defaultdict(list)
    for j, g in enumerate(groups):
        for x in g:
            index[x].append(j)
    targets = []
    for i, g in enumerate(groups):
        common = Counter(j for x in g for j in index[x] if i != j)
        targets.append(
            min(common, key=lambda j: (-common[j] / (len(g) + len(groups[j])), j))
            if common
            else int(i == 0)
        )
    return targets


def cues(vocab, items):
    index = {x: i for i, x in enumerate(vocab)}
    return [
        (len(s), sorted(index[x] for x in s if x in index))
        for s in (set(words(r.text)) for r in items)
    ]


def learn(binary, a, b):
    check(len(a) == len(b) and [q.key for q in a] == [q.key for q in b], "pair order")
    vocab = sorted({w for row in a + b for w in words(row.text)})
    x, y = cues(vocab, a), cues(vocab, b)
    model = {"vocab": vocab}
    for name, p in [("bind", range(len(b))), ("scramble", shifted(a, 13004))]:
        course = [[x[i], y[j]] for i, j in enumerate(p)]
        job = dict(op="align", inputs=len(vocab), lessons=course)
        (r,) = call(binary, "allocate", [job])
        model[name] = r["state"]
    return model


def score(binary, model, a, b, va, vb, indices):
    lex = model["vocab"]
    x, y = cues(lex, a), cues(lex, b)
    probes = [[x[i], y[j]] for i, j in indices]
    outcome = {}
    for name in ("bind", "scramble"):
        job = dict(op="align", inputs=len(lex), prior=model[name], probes=probes)
        (r,) = call(binary, "allocate", [job])
        check(r["state"] is None and r["edges"] == len(model[name]), "wrong contacts")
        outcome[name] = r["scores"]
    for name, extract in (("words", lambda text: set(words(text))), ("letters", letters)):
        first = [extract(q.text) for q in a]
        later = [extract(q.text) for q in b]
        outcome[name] = [dice(first[i], later[j]) for i, j in indices]

    def norm(row):
        return sqrt(sum(z * z for z in row))

    n, m = list(map(norm, va)), list(map(norm, vb))
    outcome["cosine"] = [
        sum(x * y for x, y in zip(va[i], vb[j], strict=True)) / max(1e-12, n[i] * m[j])
        for i, j in indices
    ]
    outcome["combined"] = [
        (u + v) * 0.5 for u, v in zip(outcome["bind"], outcome["letters"], strict=True)
    ]
    outcome["open"] = [1.0] * len(indices)
    check(
        all(len(z) == len(indices) and np.isfinite(z).all() for z in outcome.values()),
        "missing evidence",
    )
    return outcome
