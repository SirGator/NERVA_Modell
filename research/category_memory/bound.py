"""Token-level information loss. Finite upper limits are separate from transfer."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write
from role_feedback.corpus import fingerprint, sample, training
from role_memory.corpus import alphabet, encode
from .features import dictionary, shuffled, SHUFFLES
from .learn import SIZES, STEPS


def majority(keys, truth):
    counts = defaultdict(Counter)
    for k, y in zip(keys, truth, strict=True):
        counts[k][y] += 1
    table = {k: min(c, key=lambda t: (-c[t], t)) for k, c in counts.items()}
    bound = sum(max(c.values()) for c in counts.values())
    check(
        bound == sum(table[k] == y for k, y in zip(keys, truth, strict=True)), "bound not attained"
    )
    return table, dict(
        keys=len(counts),
        ambiguous=sum(len(c) > 1 for c in counts.values()),
        ceiling=bound,
        errors=len(truth) - bound,
    )


def versions(groups, stable):
    info = dictionary(groups)
    profiles = read(groups / "learning.json.gz")
    words = profiles["words"]
    traces = [read(stable / f"trace{n}.json.gz")["labels"] for n in SIZES]

    def at(j):
        return {w: [seq[j][i] for seq in traces] for i, w in enumerate(words)}

    check(at(STEPS) == info["groups"], "different snapshot")
    return dict(
        first=at(0),
        pair=info["groups"],
        stable=at(-1),
        **{str(s): shuffled(info, str(s)) for s in SHUFFLES},
    )


def views(rows, banks):
    default = (-1, -1)
    for name, d in banks.items():
        pairs = [tuple(d.get(w, default)) for q in rows for w in q.terms]
        if name == "pair":
            yield "small", [p[0] for p in pairs]
            yield "large", [p[1] for p in pairs]
        yield name, pairs
    yield "constant", [0 for q in rows for _ in q.terms]
    yield "word", [w for q in rows for w in q.terms]
    yield (
        "triple",
        [
            (q.terms[i - 1] if i > 0 else None, w, q.terms[i + 1] if i + 1 < len(q.terms) else None)
            for q in rows
            for i, w in enumerate(q.terms)
        ],
    )
    yield "sentence", [(q.terms, i) for q in rows for i in range(len(q.terms))]


def labels(lines, truth, roles):
    return [t for q in lines for t in encode(q, truth[q.key][1], roles)]


def predict(data, groups, stable, out):
    source, _, roles, truth = training(data)
    lines, hidden, _ = sample(data, "test")
    check(hidden is None, "test targets")
    banks = versions(groups, stable)
    check(signature([q.terms for q in source]) == dictionary(groups)["source"], "different corpus")
    targets = labels(source, truth, roles)
    book = {}
    predictions = {}
    for (name, keys), (second, queries) in zip(
        views(source, banks), views(lines, banks), strict=True
    ):
        check(name == second, "different input types")
        table, scores = majority(keys, targets)
        book[name] = sorted((repr(k), v) for k, v in table.items())
        predictions[name] = dict(
            train=scores,
            unseen=sum(k not in table for k in queries),
            answers=[table.get(k, 0) for k in queries],
        )
        print(name, scores, flush=True)
    save(out / "tables.json.gz", book)
    save(
        out / "frozen.json.gz",
        dict(
            inputs=fingerprint(lines),
            banks=signature(banks),
            roles=roles,
            train=len(targets),
            predictions=predictions,
            tables=signature(book),
        ),
    )


def ordered(values):
    top = {k: v["ceiling"] for k, v in values.items()}
    check(top["constant"] <= min(top.values()), "constant")
    check(max(top["small"], top["large"]) <= top["pair"], "split")
    check(
        max(v for k, v in top.items() if k not in ("triple", "sentence"))
        <= top["word"]
        <= top["triple"]
        <= top["sentence"],
        "projection",
    )


def assess(data, groups, stable, blind, out):
    saved = read(blind / "frozen.json.gz")
    book = read(blind / "tables.json.gz")
    banks = versions(groups, stable)
    rows, truth, _ = sample(data, "test", True)
    check(
        fingerprint(rows) == saved["inputs"]
        and saved["banks"] == signature(banks)
        and saved["tables"] == signature(book),
        "changed test",
    )
    # Keep every existing id. A target unseen during training can never be guessed.
    roles = saved["roles"]
    additional = sorted(set(alphabet(truth)) - set(roles))
    target = labels(rows, truth, roles + additional)
    train = {}
    results = {}
    for name, keys in views(rows, banks):
        frozen = saved["predictions"][name]
        train[name] = frozen["train"]
        table = dict(book[name])
        pred = frozen["answers"]
        check([table.get(repr(k), 0) for k in keys] == pred, "different table lookup")
        _, est = majority(keys, target)
        hits = sum(x == y for x, y in zip(pred, target, strict=True))
        check(hits <= est["ceiling"], "above ceiling")
        est.update(hits=hits, unseen=frozen["unseen"])
        results[name] = est
        print(name, train[name]["ceiling"], est, flush=True)
    ordered(train)
    ordered(results)
    write(
        out / "limits.json",
        dict(
            train=saved["train"],
            test=len(target),
            outside=target.count(0),
            new_roles=additional,
            training=train,
            results=results,
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (predict, "data groups stable out"),
        (assess, "data groups stable blind out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for name in names.split():
            cmd.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
