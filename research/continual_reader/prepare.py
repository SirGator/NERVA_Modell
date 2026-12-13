"""Reconstruct exposure counts and extend the addresses, preserving every old index."""

import argparse
from collections import Counter
from pathlib import Path
from sys import intern
from allocation.corpus import draw
from allocation.features import course as make_intent, encode as intent_inputs, vocabulary
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from role_feedback.fit import summary
from role_memory.corpus import encode as mark
from role_memory.train import fold_predictions
from category_memory.features import (
    WIDTH,
    ADDED,
    dictionary,
    lexical,
    categorical,
    transitions,
    vocab,
    encode,
)
from .corpus import training, LANGUAGES

REHEARSE = 256
ROUNDS = 8


def union(previous, more):
    known = set(previous)
    extra = [k for k in more if k not in known]
    check(len(set(extra)) == len(extra) and len(known) == len(previous), "duplicate address")
    return previous + extra


def extend(first, second):
    counts = second["counts"] | first["counts"]
    sizes = first["sizes"]
    groups = dict(first["groups"])
    for w, pair in second["groups"].items():
        if w not in first["counts"]:
            groups[w] = [i + s for i, s in zip(pair, sizes, strict=True)]
    return dict(
        counts=counts,
        groups=groups,
        sizes=[a + b for a, b in zip(sizes, second["sizes"], strict=True)],
        source=signature([first["source"], second["source"]]),
    )


def features(lines, ids, bank, fn, field):
    return [
        [intern(k) for k in row]
        for q, i in zip(lines, ids, strict=True)
        for row in fn(q, i, bank[field])
    ]


def tag_rows(lines, ids, bank, alphabet, expand):
    words = features(lines, ids, bank, lexical, "counts")
    if expand:
        alphabet = union(alphabet, vocab(words, WIDTH))
    group = features(lines, ids, bank, categorical, "groups")
    if expand:
        alphabet = union(alphabet, vocab(group, ADDED))
    qs = encode((a + b for a, b in zip(words, group, strict=True)), alphabet)
    return alphabet, qs


def sentences(lines, truth, names, rows):
    result = []
    pos = 0
    for q in lines:
        path = mark(q, truth[q.key][1], names)
        result.append([[rows[pos + i], y] for i, y in enumerate(path)])
        pos += len(path)
    check(pos == len(rows), "misaligned targets")
    return result


def exposure(rows, edges, n):
    history = Counter()
    for sentence in rows:
        prior = len(edges) - 1
        for word, y in sentence:
            history.update(word)
            if edges:
                history.update(edges[prior])
            prior = y
    return [history[i] for i in range(n)]


def consolidate(data, lang, contexts, words, readers, out):
    lines, intents, roles, truth = training(data, lang)
    ids = fold_predictions(contexts, lines)
    info = dictionary(words)
    check(signature([q.terms for q in lines]) == info["source"], "changed corpus")
    role = read(readers / "learned.json.gz")
    first = read(contexts / "best.json.gz")
    settings = load(readers / "readers.json")
    check(
        first["names"] == intents == role["intents"]
        and role["names"] == roles
        and role["mode"] == "learned"
        and first["mode"] == "D"
        and summary(role) == settings["files"]["learned"]
        and settings["context"] == signature(ids)
        and settings["source"] == signature(info),
        "incompatible reader",
    )
    x = make_intent(
        lines, {k: y for k, (y, _) in truth.items()}, first["vocabulary"], "D", "margin", ROUNDS
    )
    x.update(outputs=len(intents), save=True, probes=[], checkpoints=[])
    check(first["training"] == signature(x), "changed intent course")
    exposure1 = exposure(([a] for a in x["lessons"]), [], len(first["vocabulary"]))
    del x
    m = 1 + 2 * len(roles)
    alphabet, qs = tag_rows(lines, ids, info, role["vocab"], False)
    rows = sentences(lines, truth, roles, qs)
    edges = encode(transitions(m), alphabet)
    order = [
        sorted(range(len(lines)), key=lambda i: draw(lines[i].key, 17021 + j))
        for j in range(ROUNDS)
    ]
    check(
        role["course"]
        == signature(
            dict(
                op="trajectory",
                inputs=len(alphabet),
                outputs=m,
                sentences=rows,
                predecessors=edges,
                rounds=order,
            )
        ),
        "changed role course",
    )
    exposure2 = exposure(rows, edges, len(alphabet))
    selected = sorted(range(len(lines)), key=lambda i: draw(lines[i].key, 18001))[:REHEARSE]
    save(
        out / "memory.json.gz",
        dict(
            language=lang,
            counts=[exposure1, exposure2],
            keys=[lines[i].key for i in selected],
            contexts=[ids[i] for i in selected],
            source=signature(info),
            intent=summary(first),
            role=summary(role),
        ),
    )
    print(
        lang,
        len(lines),
        len(first["vocabulary"]),
        len(alphabet),
        sum(exposure1),
        sum(exposure2),
        flush=True,
    )


def arrange(data, previous, stored, earlier, words, contexts, prior, roles, out):
    other = next(k for k in LANGUAGES if k != previous)
    mem = read(stored / "memory.json.gz")
    first = read(prior / "best.json.gz")
    second = read(roles / "learned.json.gz")
    old = dictionary(earlier)
    lines, names, labels, truth = training(data, other)
    ids = fold_predictions(contexts, lines)
    current = dictionary(words)
    check(
        mem["language"] == previous
        and signature(old) == mem["source"]
        and summary(first) == mem["intent"]
        and summary(second) == mem["role"]
        and current["source"] == signature([q.terms for q in lines])
        and names == first["names"]
        and labels == second["names"],
        "different first state",
    )
    bank = extend(old, current)
    v = union(first["vocabulary"], vocabulary(lines, "D"))
    a, qs = tag_rows(lines, ids, bank, second["vocab"], True)
    check(max(len(v), len(a)) <= 400000, "growth")
    m = 1 + 2 * len(labels)
    edges = encode(transitions(m), a)
    check(all(len(x) == 8 for x in edges), "edge width")
    save(
        out / "inventory.json.gz",
        dict(bank=bank, intents=names, names=labels, lexicon=v, vocab=a, edges=edges),
    )

    def record(path, ls, ts, cues):
        x = intent_inputs(ls, v, "D")
        intents = [[cue, ts[q.key][0]] for q, cue in zip(ls, x, strict=True)]
        roles = sentences(ls, ts, labels, cues)
        save(out / path, dict(keys=[q.key for q in ls], lessons=intents, sentences=roles))
        print(path, len(ls), len(cues), len(v), len(a), flush=True)

    record("course.json.gz", lines, truth, qs)
    del qs
    history, _, _, previous_truth = training(data, previous)
    by_key = {q.key: q for q in history}
    selected = [by_key[k] for k in mem["keys"]]
    check(len(selected) == REHEARSE, "memory size")
    _, rq = tag_rows(selected, mem["contexts"], bank, a, False)
    record("replay.json.gz", selected, previous_truth, rq)
    write(
        out / "design.json",
        dict(
            previous=previous,
            other=other,
            old_terms=len(old["counts"]),
            new_terms=len(current["counts"]),
            shared=len(old["counts"].keys() & current["counts"].keys()),
            features=[len(v), len(a)],
            memory=signature(mem),
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (consolidate, "data lang contexts words readers out"),
        (arrange, "data previous stored earlier words contexts prior roles out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for key in names.split():
            if key in ("lang", "previous"):
                cmd.add_argument(key, choices=LANGUAGES)
            else:
                cmd.add_argument(key, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
