"""Learn when a span introduces a subrequest and how to analyze that subrequest."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from allocation.corpus import draw
from capability_lab.choice import call
from capability_lab.experiment import check, save, signature
from corroboration.evaluate import write
from role_feedback.fit import summary
from role_feedback.trajectory import course
from role_memory.corpus import Line
from role_memory.signals import vocabulary
from .trees import lessons

VIEWS = ("context", "full")


def local(terms, i):
    # The role reader consumes terms only. Offsets in this local representation
    # refer to the joined sequence, never to the full input.
    pos = 0
    bounds = []
    for t in terms:
        bounds.append((pos, pos + len(t)))
        pos += len(t) + 1
    return Line(str(i), " ".join(terms), terms, tuple(bounds))


def features(key, mode):
    parent, r, terms = key
    check(mode in VIEWS and terms, "bad child view")
    active = {("bias",), ("parent", parent), ("role", r), ("pair", parent, r)}
    if mode == "full":
        n = min(len(terms), 8)
        active.update(
            [
                ("length", n),
                ("size", r, n),
                ("first", terms[0]),
                ("last", terms[-1]),
                ("initial", r, terms[0]),
                ("final", r, terms[-1]),
                ("value", r, *terms),
            ]
        )
        for w in set(terms):
            active.update(
                [("word", w), ("inside", r, w), ("context", parent, w), ("number", w.isdigit())]
            )
            for k in (2, 3, 4):
                if len(w) > k:
                    active.update([("prefix", w[:k]), ("ending", w[-k:])])
        active.update(("adjacent", a, b) for a, b in zip(terms, terms[1:]))
    return sorted(map(repr, active))


def addresses(keys, mode, vocab):
    index = {v: i for i, v in enumerate(vocab)}
    return [[index[v] for v in features(key, mode) if v in index] for key in keys]


def train_gate(binary, decisions, mode, names):
    keys = [row[:3] for row in decisions]
    vocab = sorted({v for key in set(keys) for v in features(key, mode)})
    inputs = addresses(keys, mode, vocab)
    lessons = [
        [x, names.index(tree[0]) if tree else 0]
        for x, (*_, tree) in zip(inputs, decisions, strict=True)
    ]
    req = dict(
        op="fit",
        rule="margin",
        outputs=len(names),
        inputs=len(vocab),
        lessons=lessons,
        save=True,
        probes=[],
        checkpoints=[],
        rounds=[
            sorted(range(len(inputs)), key=lambda i: draw(str(i), 16101 + j)) for j in range(8)
        ],
    )
    (ans,) = call(binary, "allocate", [req])
    return dict(mode=mode, names=names, vocab=vocab, course=signature(req), state=ans["state"])


def train_inside(binary, internal, names):
    lines = [local(terms, i) for i, (_, terms, _) in enumerate(internal)]
    ids = [names.index(intent) for intent, _, _ in internal]
    roles = sorted({r for _, _, marks in internal for _, _, r in marks})
    truth = {str(j): (ids[j], spans) for j, (_, _, spans) in enumerate(internal)}
    vocab = vocabulary(lines, ids, "sequence", 1 + 2 * len(roles))
    req = course(lines, ids, truth, roles, vocab)
    (ans,) = call(binary, "allocate", [req])
    return dict(
        mode="sequence",
        names=roles,
        intents=names,
        vocab=vocab,
        course=signature(req),
        state=ans["state"],
    )


def memorize(decisions):
    histogram = defaultdict(Counter)
    for *key, child in decisions:
        histogram[tuple(key)][child] += 1
    # Prefer the literal on a tie, then the lexicographically first tree.
    return [
        [key, min(counts, key=lambda t: (-counts[t], t))]
        for key, counts in sorted(histogram.items())
    ]


def run(binary, data, out):
    decisions, internal, counts = lessons(data)
    names = [""] + sorted({sub[0] for *_, sub in decisions if sub})
    print(counts, names, flush=True)
    table = memorize(decisions)
    save(out / "memory.json.gz", table)
    files = {}
    for mode in (*VIEWS, "inside"):
        net = (
            train_inside(binary, internal, names)
            if mode == "inside"
            else train_gate(binary, decisions, mode, names)
        )
        save(out / (mode + ".json.gz"), net)
        files[mode] = summary(net)
        print(mode, files[mode], flush=True)
    write(
        out / "training.json",
        dict(files=files, names=names, counts=counts, memory=signature(table), keys=len(table)),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
