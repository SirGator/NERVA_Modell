"""Restrict the original joins to identical word sequences in the translated raw source."""

import argparse
from collections import defaultdict
import csv
import gzip
from pathlib import Path

from allocation.corpus import partition
from capability_lab.experiment import read, save, check, signature
from corroboration.evaluate import write, read as load
from .sources import normalized, view, file, rows, translated
from .capacity import sweep
from .dispatch import seal, finish
from .assessment import audit


def origins(extra):
    mapping = defaultdict(set)
    with gzip.open(file(extra, "train.csv.gz"), "rt", encoding="utf-8", newline="") as stream:
        for record in csv.DictReader(stream):
            key = normalized(record["answer_normalised"]), normalized(record["answer_de"])
            mapping[key].add(normalized(record["answer"]))
    return mapping


def exact(mapping, en, de):
    return mapping.get((en, normalized(de))) == {en}


def prepare(data, extra, source, out):
    mapping = origins(extra)
    translations = translated(extra)
    report = {}
    for part, size in [("train", 6801), ("validation", 1151), ("test", 1658)]:
        linked = {q.key: q for q in rows(data, extra, translations, part)}
        a = view(source, part, "first")
        b = view(source, part, "second")
        check([q.key for q in a] == [q.key for q in b], "pair order")
        check(
            all(
                (r.text,) == linked[r.key].alternatives and s.text == linked[r.key].original
                for r, s in zip(a, b, strict=True)
            ),
            "translation",
        )
        keep = {q.key for q in a if exact(mapping, linked[q.key].en, q.text)}
        check(len(keep) == size, "source count")
        record = dict(counts=dict(paired=size, excluded=len(a) - size))
        for stage, items in [("first", a), ("second", b)]:
            chosen = [[q.key, q.text] for q in items if q.key in keep]
            record[stage] = signature(chosen)
            write(out / f"{part}-{stage}.json", chosen)
        report[part] = record
    write(out / "groups.json", load(source / "groups.json"))
    write(out / "joins.json", report)
    print({k: v["counts"] for k, v in report.items()})


def filter_folds(source, original, out):
    ids = {q.key for q in view(source, "train", "first")}
    groups = load(source / "groups.json")
    seen = set()
    for i in range(8):
        doc = read(original / f"fold-{i}.json.gz")
        index = [j for j, k in enumerate(doc["keys"]) if k in ids]
        for name in ("keys", "first", "second", "attributes", "targets"):
            doc[name] = [doc[name][j] for j in index]
        check(
            all(groups[k] == i for k in doc["keys"]) and not seen.intersection(doc["keys"]),
            "fold leakage",
        )
        seen.update(doc["keys"])
        save(out / f"fold-{i}.json.gz", doc)
    check(seen == ids, "incomplete course")


def reference(original, source, early, later, out):
    start = read(early / "first.json.gz")
    end = read(later / "later.json.gz")
    keys = audit(original, start, end)
    lookup = {k: i for i, k in enumerate(keys)}
    a = view(source, "test", "first")
    indices = [lookup[q.key] for q in a]
    seal(
        out,
        a,
        [start["values"][i] for i in indices],
        [start["rows"][i] for i in indices],
        start["limits"],
        start["weight"],
        start["config"],
    )
    b = view(source, "test", "second")
    finish(out, read(out / "first.json.gz"), a, b, [end["values"][i] for i in indices])


def capacity(binary, data, extra, out):
    train, _, y = partition(data, "train", True)
    labels = defaultdict(set)
    for r in train:
        labels[r.group].add(y[r.key])
    linked = rows(data, extra, translated(extra), "train")
    mapping = origins(extra)
    pairs = [
        q for q in linked if len(labels[normalized(q.original)]) > 1 and len(q.alternatives) == 1
    ]
    check(len(pairs) == 27, "conflicts")
    keep = [
        (q.original, q.alternatives[0], y[q.key])
        for q in pairs
        if exact(mapping, q.en, q.alternatives[0])
    ]
    summary = {}
    saved = {}
    for mode in ("first", "copy", "pair"):
        summary[mode], saved[mode] = sweep(binary, keep, mode)
    check(saved["first"] == saved["copy"], "copy")
    write(out / "capacity.json", summary)
    save(out / "curves.json.gz", saved)
    print("confirmed", len(keep), {k: v["weights"] for k, v in summary.items()})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    steps = p.add_subparsers(dest="action", required=True)
    for name, args in {
        "prepare": "data extra source out",
        "filter_folds": "source original out",
        "reference": "original source early later out",
        "capacity": "binary data extra out",
    }.items():
        sub = steps.add_parser(name)
        for arg in args.split():
            sub.add_argument(arg, type=Path)
    opt = vars(p.parse_args())
    {
        "prepare": prepare,
        "filter_folds": filter_folds,
        "reference": reference,
        "capacity": capacity,
    }[opt.pop("action")](**opt)
