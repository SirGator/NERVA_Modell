"""Post-hoc coverage at fixed ranks. No reranking or new weights."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from capability_lab.experiment import read, save, signature, check
from corroboration.evaluate import write
from .pairs import inputs, labels, pairs, disjoint
from .trial import triples
from .candidates import shortlist
from .ask import build
from .network import words

RANKS = (1, 3, 8)


def propose(binary, root, out):
    for free in (False, True):
        reader = build(binary, root, free)
        for part in ["free"] if free else ["test", "gs"]:
            split = "test" if free else part
            x = inputs(root / ("free" if free else "data"), split)
            if free:
                doc = read(root / "transfer/test_all.json.gz")
                expected = doc["pred"][reader.mode]
            else:
                doc = read(root / reader.mode / (part + "_answers.json.gz"))
                expected = [q["span"] for q in doc["auto"]]
            check(doc["digest"] == signature(x), "wrong test")
            ranked = []
            for j in range(0, len(x), 8000):
                rows = reader.query(x[j : j + 8000], details=True)
                ranked.extend(shortlist(r, max(RANKS)) for r in rows)
            check([r[0] for r in ranked] == expected, "rank one differs")
            save(out / (part + "_ranks.json.gz"), dict(digest=doc["digest"], ranked=ranked))
            print(part, len(ranked), flush=True)


def summarize(x, y, ranked, p):
    choices = defaultdict(Counter)
    errors = Counter()
    for q, t, c in zip(x, y, ranked, strict=True):
        choices[tuple(q["tokens"]), tuple(words(q["question"]))][tuple(t)] += 1
        h = c[0]
        if h == t:
            continue
        if disjoint(h, t):
            errors["apart"] += 1
        elif h[0] == t[0] or h[1] == t[1]:
            errors["one_boundary"] += 1
        else:
            errors["two_boundaries"] += 1
    sets = {"single": [(i,) for i in range(len(x))]}
    if p is not None:
        sets.update(pair=list(pairs(x, p, y)), triple=list(triples(x, p, y)))
    recall = {}
    for name, cases in sets.items():
        counts = {
            str(k): sum(all(y[i] in ranked[i][:k] for i in ids) for ids in cases) for k in RANKS
        }
        recall[name] = dict(n=len(cases), **counts)
    check(sum(errors.values()) == len(x) - recall["single"]["1"], "bad error counts")
    return dict(
        recall=recall,
        errors=errors,
        unique=len(choices),
        conflicting=sum(len(c) > 1 for c in choices.values()),
        ceiling=sum(max(c.values()) for c in choices.values()),
    )


def assess(root, out):
    report = {}
    for part in ("test", "gs", "free"):
        folder, split = (root / "free", "test") if part == "free" else (root / "data", part)
        x = inputs(folder, split)
        y = labels(folder, split, "targets")
        p = None if part == "free" else labels(folder, split, "locations")
        doc = read(out / (part + "_ranks.json.gz"))
        check(doc["digest"] == signature(x), "changed data")
        report[part] = summarize(x, y, doc["ranked"], p)
        print(part, report[part], flush=True)
    write(out / "coverage.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("propose", "assess"))
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    if args.action == "propose":
        if not args.binary:
            parser.error("--binary required")
        propose(args.binary, args.root, args.out)
    else:
        assess(args.root, args.out)
