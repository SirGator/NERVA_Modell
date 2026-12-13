"""Role features and legal sequence search. Every scored potential comes from NERVA contacts."""

from collections import Counter

import numpy as np
from allocation.features import order
from allocation.freeze import verify
from capability_lab.choice import call
from capability_lab.experiment import check
from .corpus import encode, predictions

MODES = ("word", "near", "intent", "joint", "sequence")


def receptive(terms, i, label, mode):
    w = terms[i]
    n = len(terms)
    # Replicating the centre channels gives complete words more influence than a short suffix.
    basic = {
        "",
        "W:" + w,
        "W2:" + w,
        "W3:" + w,
        "L:" + str(min(12, len(w))),
        "S:" + str((w.isalpha(), w.isnumeric(), any(c.isdigit() for c in w))),
    }
    for size in range(1, 6):
        if len(w) > size:
            basic.update(("A:" + w[:size], "Z:" + w[-size:]))
    if mode == "word":
        return basic

    def near(delta):
        return terms[i + delta] if 0 <= i + delta < n else "#"

    x, y = near(-1), near(1)
    more = {
        "First:" + str(min(i, 3)),
        "Last:" + str(min(n - 1 - i, 3)),
        f"B:{x} {w}",
        f"F:{w} {y}",
        f"M:{x} {y}",
    }
    for d in (-2, -1, 1, 2):
        s = near(d)
        more.add(f"N{d}:{s}")
        if abs(d) == 1:
            more.update((f"U{d}:{s[:3]}", f"V{d}:{s[-3:]}", f"E{d}:{s}"))
    if mode == "near":
        return basic | more
    ctx = {f"I{k}:{label}" for k in range(4)}
    if mode in ("joint", "sequence"):
        for dx, t in ((-1, x), (0, w), (1, y)):
            ctx.update((f"J{dx}:{label} {t}", f"K{dx}:{label} {t[-3:]}"))
    return basic | more | ctx


def recurrent(j):
    return [f"T{k}:{j}" for k in range(4)]


def vocabulary(lines, intents, mode, m):
    check(mode in MODES, "mode")
    cnt = Counter()
    for q, c in zip(lines, intents, strict=True):
        for i in range(len(q.terms)):
            cnt.update(receptive(q.terms, i, c, mode))
    names = {f for f, n in cnt.items() if n >= 2 or f.startswith(("W:", "W2:", "W3:", "I"))}
    if mode == "sequence":
        names.update(t for j in range(m + 1) for t in recurrent(j))
    check(0 < len(names) <= 200000, "vocabulary too large")
    return sorted(names)


def addresses(line, label, mode, index):
    return [
        sorted(index[f] for f in receptive(line.terms, i, label, mode) if f in index)
        for i in range(len(line.terms))
    ]


def train_job(lines, intents, y, names, vocab, mode):
    index = {f: i for i, f in enumerate(vocab)}
    m = 1 + 2 * len(names)
    lessons = []
    spans = []
    for q, c in zip(lines, intents, strict=True):
        target = encode(q, y[q.key][1], names)
        inputs = addresses(q, c, mode, index)
        prev = m
        start = len(lessons)
        for word, t in zip(inputs, target, strict=True):
            if mode == "sequence":
                word = sorted(word + [index[f] for f in recurrent(prev)])
            lessons.append([word, t])
            prev = t
        spans.append(range(start, len(lessons)))
    rounds = [[j for i in order(lines, e) for j in spans[i]] for e in range(8)]
    return dict(
        op="fit",
        rule="margin",
        outputs=m,
        inputs=len(index),
        lessons=lessons,
        rounds=rounds,
        checkpoints=[],
        save=True,
        probes=[],
    )


def currents(binary, model, lines, intents):
    mode = model["mode"]
    index = {f: i for i, f in enumerate(model["vocab"])}
    m = model["state"]["outputs"]
    req = [row for q, c in zip(lines, intents, strict=True) for row in addresses(q, c, mode, index)]
    n = len(req)
    if mode == "sequence":
        req.extend(sorted(index[t] for t in recurrent(j)) for j in range(m + 1))
    (r,) = call(binary, "allocate", [dict(op="probe", state=model["state"], probes=req)])
    verify(model["state"], req, r)
    scores = np.array(r["currents"], dtype=np.float64)
    check(scores.shape == (len(req), m) and np.isfinite(scores).all(), "signals")
    return scores[:n], scores[n:]


def legal(transitions):
    # Predecessor m is the start of the sentence. Odd labels begin a span.
    m = transitions.shape[1]
    check(transitions.shape == (m + 1, m) and m % 2 == 1, "transition dimensions")
    matrix = transitions.copy()
    for j in range(2, m, 2):
        matrix[:, j] = -np.inf
        matrix[j - 1 : j + 1, j] = transitions[j - 1 : j + 1, j]
    return matrix


def best_path(emission, transition):
    # Delayed inhibition forbids a continuation from the wrong role.
    m = emission.shape[1]
    best = emission[0] + transition[m]
    pointers = []
    for word in emission[1:]:
        options = best[:, None] + transition[:m]
        previous = options.argmax(axis=0)
        pointers.append(previous)
        best = word + options[previous, np.arange(m)]
    j = int(best.argmax())
    path = [j]
    for previous in reversed(pointers):
        j = int(previous[j])
        path.append(j)
    return path[::-1]


def extract(lines, intents, names, scores, transitions, mode="full"):
    check(mode in ("full", "cut", "local"), "decoder")
    edges = (
        legal(transitions if mode == "full" else np.zeros_like(transitions))
        if len(transitions) and mode != "local"
        else None
    )
    tags = []
    offset = 0
    for q in lines:
        n = len(q.terms)
        values = scores[offset : offset + n]
        tags.append(values.argmax(axis=1).tolist() if edges is None else best_path(values, edges))
        offset += n
    check(offset == len(scores), "wrong word count")
    return predictions(lines, intents, tags, names)
