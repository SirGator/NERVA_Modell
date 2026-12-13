"""Induce gates from question patterns, optionally using demonstrations in training only."""

import argparse
from collections import Counter
from functools import lru_cache
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write
from .pairs import inputs, labels
from .network import words

METHODS = ("hash", "bag", "small", "form", "grounded")


def normalize(a):
    return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)


def frequent(tokens, n):
    counts = Counter(tokens)
    return sorted(counts, key=lambda t: (-counts[t], t))[:n]


def pattern(question, vocab):
    return tuple(t if t in vocab else "*" for t in words(question.casefold()))


def features(seq, bag=False):
    terms = Counter(("token", t) for t in seq)
    if not bag:
        terms["first", seq[0]] += 3
        for i, k in enumerate(seq):
            terms["left", i, k] += 1
            terms["right", len(seq) - i, k] += 1
        for a, b in zip(seq, seq[1:]):
            terms["pair", a, b] += 2
    return terms


def design(shapes, bag=False):
    indices = {}
    rows = []
    for s in shapes:
        row = features(s, bag)
        rows.append([(indices.setdefault(k, len(indices)), x) for k, x in row.items()])
    matrix = np.zeros((len(rows), len(indices)), np.float32)
    for i, r in enumerate(rows):
        for j, v in r:
            matrix[i, j] = v
    return normalize(matrix)


def winners(x, weights, n):
    # Deterministic farthest-first seeding, followed by weighted spherical k-means.
    centers = [int(weights.argmax())]
    scores = x @ x[centers[0]]
    while len(centers) < n:
        err = np.maximum(0, 1 - scores) * np.sqrt(weights)
        idx = int(err.argmax())
        check(err[idx] > 1e-5, "too many groups")
        scores = np.maximum(scores, x @ x[idx])
        centers.append(idx)
    prototypes = x[centers]
    last = None
    for _ in range(24):
        ids = np.argmax(x @ prototypes.T, axis=1)
        if np.array_equal(ids, last):
            break
        last = ids
        # The winning prototype integrates each observation of its patterns.
        new = np.zeros_like(prototypes)
        np.add.at(new, ids, x * weights[:, None])
        prototypes = normalize(new)
    return ids.tolist()


def side(n):
    return (-1 if n < 0 else 1) * min(6, abs(n))


def environment(tokens, p, span, common):
    a, b = span

    def code(i):
        if not 0 <= i < len(tokens):
            return 0
        word = tokens[i]
        return common.get(
            word.casefold(), 1 + int(word[:1].isupper()) + 2 * int(word[:1].isdigit())
        )

    yield ("start", side(a - p)), 3
    yield ("end", side(b - 1 - p)), 3
    yield ("width", min(b - a, 6)), 1
    yield ("side", a < p, b <= p), 4
    for i, j in enumerate((a - 1, a, b - 1, b)):
        yield ("near", i, code(j)), 2


def profiles(x, ids, pos, y, n, shape_matrix):
    common = {
        t: i + 8
        for i, t in enumerate(frequent((s.casefold() for row in x for s in row["tokens"]), 128))
    }
    entries = {}
    m = np.zeros((n, 640), np.float32)
    for row, j, p, span in zip(x, ids, pos, y, strict=True):
        for k, w in environment(row["tokens"], p, span, common):
            m[j, entries.setdefault(k, len(entries))] += w
    m = m[:, : len(entries)]
    # Pool three pseudo-observations through shared question features.
    share = shape_matrix.T @ m
    share /= np.maximum(share.sum(1, keepdims=True), 1e-8)
    neighbors = shape_matrix @ share
    neighbors /= np.maximum(neighbors.sum(1, keepdims=True), 1e-8)
    return normalize(np.sqrt(m + 3 * m[0].sum() / max(1, ids.count(0)) * neighbors))


def fit(items, pos, spans):
    vocab = frequent((w for q in items for w in words(q["question"].casefold())), 32)
    terms = set(vocab)
    pats = [pattern(q["question"], terms) for q in items]
    counts = Counter(pats)
    shapes = sorted(counts, key=lambda s: (-counts[s], s))
    weights = np.array([counts[s] for s in shapes], np.float32)
    lookup = {s: i for i, s in enumerate(shapes)}
    ids = [lookup[s] for s in pats]
    form = design(shapes)
    grounded = profiles(items, ids, pos, spans, len(shapes), form)
    index = {
        "hash": [int(signature([20010, s]), 16) % 32 for s in shapes],
        "bag": winners(design(shapes, True), weights, 32),
        "small": winners(form, weights, 8),
        "form": winners(form, weights, 32),
        "grounded": winners(grounded, weights, 32),
    }
    return dict(vocab=vocab, shapes=shapes, counts=weights.astype(int).tolist(), index=index)


class Gates:
    def __init__(self, bank):
        self.vocab = set(bank["vocab"])
        self.index = bank["index"]
        self.shapes = list(map(tuple, bank["shapes"]))
        self.lookup = {s: i for i, s in enumerate(self.shapes)}
        self.tables = {}
        self.nearest = lru_cache(maxsize=16384)(self._nearest)

    def _nearest(self, shape, bag):
        # A rare order of familiar bag tokens must still have the same route.
        if shape in self.lookup:
            return self.lookup[shape]
        if bag not in self.tables:
            signals = {}
            for i, s in enumerate(self.shapes):
                f = features(s, bag)
                scale = sum(v * v for v in f.values()) ** -0.5
                for k, v in f.items():
                    signals.setdefault(k, []).append((i, v * scale))
            self.tables[bag] = {
                k: (np.array([j for j, v in rows]), np.array([v for j, v in rows]))
                for k, rows in signals.items()
            }
        scores = np.zeros(len(self.shapes))
        for k, v in sorted(features(shape, bag).items()):
            row = self.tables[bag].get(k)
            if row is not None:
                scores[row[0]] += v * row[1]
        return int(scores.argmax())

    def route(self, items):
        by_mode = {k: [] for k in METHODS}
        known = []
        for q in items:
            shape = pattern(q["question"], self.vocab)
            known.append(shape in self.lookup)
            ordered = self.nearest(shape, False)
            unordered = self.nearest(shape, True)
            for k in METHODS:
                j = unordered if k == "bag" else ordered
                by_mode[k].append(self.index[k][j])
        return by_mode, known


def build(data, out):
    x = inputs(data, "train")
    net = fit(x, labels(data, "train", "locations"), labels(data, "train", "targets"))
    save(out / "gates.json.gz", net)
    route = Gates(net)
    for part in ("train", "dev", "test", "gs"):
        if part != "train":
            x = inputs(data, part)
        codes, known = route.route(x)
        print(part, sum(known), len(x), {k: len(set(v)) for k, v in codes.items()}, flush=True)
        save(
            out / (part + "_codes.json.gz"),
            dict(indices=codes, known=known, inputs=signature(x), net=signature(net)),
        )
    summary = {}
    for k, index in net["index"].items():
        hist = Counter()
        for i, c in zip(index, net["counts"], strict=True):
            hist[i] += c
        summary[k] = [hist[i] for i in range(len(hist))]
    write(
        out / "gates.json", dict(digest=signature(net), patterns=len(net["shapes"]), sizes=summary)
    )


def load_gates(path):
    return Gates(read(path / "gates.json.gz"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "out"):
        p.add_argument(name, type=Path)
    build(**vars(p.parse_args()))
