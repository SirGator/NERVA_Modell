"""Fixed sensory encoding, local teaching orders and a word-count control."""

from collections import Counter
import numpy as np
from capability_lab.experiment import check
from .corpus import words, draw

MODES = ("W", "P", "C", "D")
RULES = ("margin", "mistake")
EPOCHS = (1, 3, 8)


def features(text, mode):
    check(mode in MODES, "unknown feature condition")
    terms = words(text)
    result = {"W" + x for x in terms}
    if mode != "W":
        result.update("P" + a + " " + b for a, b in zip(terms, terms[1:]))
    if mode in ("C", "D"):
        for t in set(terms):
            x = "^" + t + "$"
            for k in (3, 4, 5):
                result.update("C" + x[i : i + k] for i in range(len(x) - k + 1))
    if mode == "D":
        result.update(str(n) + t for t in terms for n in range(3))
    return result


def vocabulary(items, mode):
    counts = Counter()
    for q in items:
        counts.update(features(q.text, mode))
    return [""] + sorted(k for k, n in counts.items() if k[0] != "P" and k[0] != "C" or n >= 2)


def encode(items, vocab, mode):
    rows = {x: j for j, x in enumerate(vocab)}
    check(len(rows) == len(vocab) and rows[""] == 0, "invalid vocabulary")
    return [[0] + sorted(rows[u] for u in features(q.text, mode) if u in rows) for q in items]


def order(items, epoch):
    return sorted(range(len(items)), key=lambda i: draw(items[i].key, 12821 + epoch))


def course(items, truth, vocab, mode, rule, epochs):
    rows = encode(items, vocab, mode)
    return dict(
        op="fit",
        rule=rule,
        inputs=len(vocab),
        outputs=60,
        lessons=[[row, truth[e.key]] for e, row in zip(items, rows, strict=True)],
        rounds=[order(items, i) for i in range(epochs)],
    )


def counts(lessons, probes, width, ports):
    frequencies = np.ones((width, ports), dtype=np.int32)
    prior = np.ones(ports, dtype=np.int32)
    for cue, y in lessons:
        prior[y] += 1
        frequencies[cue[1:], y] += 1
    logp = np.log(frequencies) - np.log(frequencies[1:].sum(axis=0))
    logp[0] = np.log(prior)
    return [int(np.argmax(logp[cue].sum(axis=0))) for cue in probes]


def choose(results):
    return min(
        results,
        key=lambda r: (-r["correct"], r["epoch"], r["inputs"], r["rule"], r["readout"], r["mode"]),
    )
