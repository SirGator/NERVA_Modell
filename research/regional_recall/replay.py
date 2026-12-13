"""Independently replay all outputs, including ties, from the frozen edges."""

from itertools import product
import numpy as np
from scipy.sparse import csr_matrix
from regionalization.trial import ensure, unpack
from .trial import ANSWER, FLIP, TRAIN, TEST, DRIVES, DELAYS, WIDTH, heldout, lessons

NTRAIN = 32 * TRAIN


def matrix(edges, mask=None):
    n, k = edges.shape
    weights = np.ones(edges.size, np.int8) if mask is None else mask.ravel().astype(np.int8)
    # eliminate_zeros compacts column indices in place. Never share them with the graph.
    result = csr_matrix((weights, edges.flatten(), np.arange(n + 1) * k), shape=(n, n))
    result.eliminate_zeros()
    return result


def topology(r, n, seed):
    edges = np.asarray(r["edges"], dtype=np.int32)
    ensure(edges.shape == (n, WIDTH) and r["seed"] == seed, "edge dimensions")
    ensure(np.array_equal(edges[:, 0], (np.arange(n) - 1) % n), "broken cycle")
    ensure(
        np.all((edges >= 0) & (edges < n)) and np.all(edges != np.arange(n)[:, None]),
        "invalid edge",
    )
    ensure(np.all(np.diff(np.sort(edges), axis=1) > 0), "duplicate edge")
    t = np.asarray(r["threshold"], dtype=np.int8)[:, None]
    ensure(t.shape == (n, 1) and np.all((2 <= t) & (t <= 8)), "threshold")
    return edges, matrix(edges), t


def xgrid(doc):
    n, seed = doc["n"], doc["seed"]
    _, probes, pairs = lessons(seed, n)
    ensure(doc["pairs"] == pairs.tolist(), "wrong split")
    all_inputs = [v["input"] for v in probes["lessons"]] + probes["tests"]

    def collect(key):
        return np.concatenate([unpack(v[key]) for v in all_inputs], axis=1).astype(np.int8)

    x, q = collect("history"), collect("cue")
    unseen = heldout(pairs)
    y = np.eye(4, dtype=np.float32)[np.tile(ANSWER, TRAIN)]
    train = np.tile(~unseen, TRAIN)
    y0 = y * train[:, None]
    ensure((y0.sum(axis=0) == 192).all(), "unequal teaching")
    for tag, target in (("withheld", y0), ("complete", y)):
        given = np.vstack([unpack(p[tag]).T for p in probes["lessons"]])
        ensure(np.array_equal(given, target), "wrong demonstration")
    ensure(np.array_equal(x[:, ::2], x[:, 1::2]), "future cue in history")
    # Every second bit repeats one fixed cue across the 16 histories of a rendering.
    for j in (0, 1):
        block = q[:, j::2].reshape(n, TRAIN + TEST, 16)
        ensure((block == block[:, :, :1]).all(), "past value in present cue")
    positions = np.array([[4 * a + b, 4 * b + a] for a, b in pairs]).ravel()
    quartet = (positions[:, None] * 2 + np.arange(2)).ravel()
    ensure(np.array_equal(np.sort(quartet), np.flatnonzero(unseen)), "unbalanced quartet")
    quarter = (quartet[None, :] + 32 * np.arange(TEST)[:, None]).ravel()
    flip = np.arange(len(quarter)) ^ 2
    ensure(np.array_equal(quarter[flip] % 32, FLIP[quarter % 32]), "wrong reversal")
    seen = np.flatnonzero(np.tile(~unseen, TEST))
    return dict(
        x=x, q=q, teach=[y0, y], truth=np.tile(ANSWER, TEST), quarter=quarter, seen=seen, flip=flip
    )


def gate(current, cue, threshold, drive):
    ensure(drive in DRIVES, "drive out of range")
    condition = (cue > 0) & (current > 0)
    if drive == "integrate":
        condition |= current >= threshold
    return condition


def winner(z):
    top = z.max(axis=1, keepdims=True)
    strict = (z == top).sum(axis=1) == 1
    return np.where(strict, z.argmax(axis=1), -1)


def decode(z, y):
    pred = winner(z)
    tags = np.arange(len(y))
    against = z.copy()
    against[tags, y] = -np.inf
    return dict(
        hits=int((pred == y).sum()),
        quartets=int((pred == y).reshape(-1, 4).all(axis=1).sum()),
        silent=int((pred < 0).sum()),
        margin=float((z[tags, y] - against.max(axis=1)).mean()),
    )


def replay_one(r, data, doc):
    n = doc["n"]
    _, adj, t = topology(r, n, doc["seed"])
    h = data["x"]
    expected = {
        (a["delay"], a["drive"]): a["replies"] for a in doc["answers"] if a["name"] == r["name"]
    }
    ensure(set(expected) == set(product(DELAYS, DRIVES)), "missing schedule")
    rows = []
    main = None
    for delay in range(max(DELAYS) + 1):
        current = adj @ h
        if delay in DELAYS:
            for drive in DRIVES:
                response = gate(current, data["q"], t, drive)
                given = expected[delay, drive]
                for index, lesson in enumerate(("held", "full")):
                    weights = response[:, :NTRAIN] @ data["teach"][index]
                    scores = response[:, NTRAIN:].T @ weights
                    ensure(np.all(scores < 2**24), "integer precision bound")
                    guess = winner(scores)
                    check = np.vstack([unpack(a[index]).T for a in given])
                    exact = guess[:, None] == np.arange(4)
                    ensure(np.array_equal(check, exact), "Rust output disagrees with scores")
                    held = data["quarter"]
                    seen = data["seen"]
                    zs = scores[held]
                    ys = data["truth"][held]
                    summary = decode(zs, ys)
                    rows.append(
                        dict(
                            mode=r["name"],
                            n=n,
                            seed=doc["seed"],
                            drive=drive,
                            delay=delay,
                            lesson=lesson,
                            all_hits=int((guess == data["truth"]).sum()),
                            seen_hits=int((guess[seen] == data["truth"][seen]).sum()),
                            activity=float(response[:, NTRAIN:].mean()),
                            **summary,
                        )
                    )
                    if delay == 1 and drive == "coincide" and index == 0:
                        main = dict(
                            weights=weights, baseline=summary, scores=zs.astype(np.int64).tolist()
                        )
        h = (current >= t).astype(np.int8)
    return rows, main
