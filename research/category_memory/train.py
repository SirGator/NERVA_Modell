"""Train the five controlled readers with identical sentence order and target paths."""

import argparse
from dataclasses import replace
from pathlib import Path
from sys import intern
from allocation.corpus import draw
from capability_lab.choice import call
from capability_lab.experiment import check, save, signature
from corroboration.evaluate import write
from role_feedback.corpus import training
from role_feedback.fit import summary
from role_memory.corpus import encode as tags
from role_memory.train import fold_predictions
from .features import (
    WIDTH,
    ADDED,
    READERS,
    lexical,
    categorical,
    shuffled,
    transitions,
    vocab,
    encode,
    dictionary,
)


def encode_all(lines, ids, fn, lexicon, width):
    keys = [
        [intern(f) for f in row]
        for q, i in zip(lines, ids, strict=True)
        for row in fn(q, i, lexicon)
    ]
    alphabet = vocab(keys, width)
    return alphabet, encode(keys, alphabet)


def fit(binary, words, plain, extra, additional, names, group, roles, orders, targets):
    m = 1 + 2 * len(roles)
    shift = len(words)
    trans = transitions(m)
    bank = words + extra + [v for row in trans for v in row]
    check(len(bank) == len(set(bank)) <= 200000, "channel collision")
    ids = encode(trans, bank)
    sentences = []
    pos = 0
    for marks in targets:
        row = []
        for y in marks:
            a = plain[pos]
            if extra:
                a = a + [shift + x for x in additional[pos]]
            row.append([a, y])
            pos += 1
        sentences.append(row)
    check(pos == len(plain) and (not extra or pos == len(additional)), "different sentences")
    req = dict(
        op="trajectory",
        inputs=len(bank),
        outputs=m,
        sentences=sentences,
        predecessors=ids,
        rounds=orders,
    )
    print(group, len(sentences), pos, len(bank), flush=True)
    (reply,) = call(binary, "allocate", [req])
    model = dict(
        vocab=bank,
        state=reply["state"],
        intents=names,
        names=roles,
        mode=group,
        course=signature(req),
    )
    return model, reply["stats"]


def lowercase(q):
    """Make only the token form channel case-blind, including expanding Unicode rules."""
    pieces = []
    offsets = []
    start = 0
    for a, b in q.offsets:
        piece = q.text[a:b].lower()
        pieces.append(piece)
        offsets.append((start, start + len(piece)))
        start += len(piece) + 1
    return replace(q, text=" ".join(pieces), offsets=tuple(offsets))


def run(binary, data, context, groups, out, lowercase_forms=False, *, readers=READERS):
    lines, intents, roles, truth = training(data)
    ids = fold_predictions(context, lines)
    info = dictionary(groups)
    check(info["source"] == signature([q.terms for q in lines]), "different training words")
    orders = [
        sorted(range(len(lines)), key=lambda i: draw(lines[i].key, 17021 + j)) for j in range(8)
    ]
    targets = [tags(q, truth[q.key][1], roles) for q in lines]
    queries = [lowercase(q) for q in lines] if lowercase_forms else lines
    base, plain = encode_all(queries, ids, lexical, info["counts"], WIDTH)
    record = dict(
        source=signature(info),
        context=signature(ids),
        plain=len(base),
        order=signature(orders),
        files={},
        updates={},
    )
    for mode in READERS[:2] if lowercase_forms else readers:
        lookup = shuffled(info, mode)
        extra, active = encode_all(lines, ids, categorical, lookup, ADDED) if lookup else ([], [])
        check(len(extra) == (ADDED if lookup else 0), "different vocabulary sizes")
        net, stats = fit(binary, base, plain, extra, active, intents, mode, roles, orders, targets)
        save(out / (mode + ".json.gz"), net)
        record["files"][mode] = summary(net)
        record["updates"][mode] = stats
        print(mode, record["files"][mode], stats[-1], flush=True)
        del net, extra, active
    write(out / "readers.json", record)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "context", "groups", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--lowercase-forms", action="store_true")
    run(**vars(p.parse_args()))
