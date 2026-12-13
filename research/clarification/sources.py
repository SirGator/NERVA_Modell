"""Join the two language views by an unambiguous English source, without task labels."""

import argparse
from collections import defaultdict, Counter
from dataclasses import dataclass
import csv
import gzip
from hashlib import sha256
from pathlib import Path
from allocation.corpus import partition, words, draw, SPLITS, Utterance
from capability_lab.experiment import check, signature
from corroboration.evaluate import write, read

SHA = {
    "train.csv.gz": "4a5d39c8aec0741c10f696aca051cbc01d0963b116698269bd38fa12ce36cf98",
    "train.parquet": "9c8b3ce8a96ec3b0d4aee104d8778d9f6bacdbd18f2cea232f6d8333d24401b1",
    "validation.parquet": "cf22bf142963c86ee164c5bb1fe22c67c1261df5c52dfd7217ea87b977c7bb43",
    "test.parquet": "c418da9a5f3a7425b5cf44941bcea032a31040dbda2da85e0dd9323785c7731e",
}


def normalized(text):
    return " ".join(words(text))


def file(root, name):
    f = root / name
    check(sha256(f.read_bytes()).hexdigest() == SHA[name], "changed " + name)
    return f


def translated(root):
    views = defaultdict(dict)
    with gzip.open(file(root, "train.csv.gz"), "rt", encoding="utf-8", newline="") as stream:
        for record in csv.DictReader(stream):
            source = normalized(record["answer_normalised"])
            target = record["answer_de"]
            group = normalized(target)
            if source and group:
                views[source].setdefault(group, target)
    return views


@dataclass(frozen=True)
class Source:
    key: str
    en: str
    original: str
    alternatives: tuple

    def markers(self):
        return {("en", self.en), ("de", normalized(self.original))} | {
            ("de", normalized(x)) for x in self.alternatives
        }


def rows(data, extra, views, split):
    import pyarrow.parquet as pq

    items, _, empty = partition(data, split)
    table = pq.read_table(
        file(extra, split + ".parquet"), columns=["id", "utt", "locale", "partition"]
    )
    check(
        set(table["locale"].to_pylist()) == {"en-US"}
        and set(table["partition"].to_pylist()) == {SPLITS[split][0]}
        and empty is None,
        "locale",
    )
    english = dict(zip(table["id"].to_pylist(), table["utt"].to_pylist(), strict=True))
    check(len(english) == len(table) and set(english) == {q.key for q in items}, "source ids")
    out = []
    for q in items:
        en = normalized(english[q.key])
        check(bool(en), "missing English text")
        out.append(Source(q.key, en, q.text, tuple(views.get(en, {}).values())))
    return out


def assignment(train):
    # All rows, even those discarded for primary questions, connect components.
    parents = {r.key: r.key for r in train}

    def find(k):
        while parents[k] != k:
            parents[k] = parents[parents[k]]
            k = parents[k]
        return k

    owner = {}
    for r in train:
        for group in sorted(r.markers()):
            a, b = find(r.key), find(owner.setdefault(group, r.key))
            parents[max(a, b)] = min(a, b)
    folds = {k: int(draw(find(k), 13000), 16) % 8 for k in parents}
    check(set(folds.values()) == set(range(8)), "empty fold")
    check(
        all(folds[r.key] == folds[owner[g]] for r in train for g in r.markers()),
        "connected leakage",
    )
    return folds


def align(block, previous):
    first, second, seen, counts = [], [], set(), Counter()
    for r in block:
        marks = r.markers()
        if len(r.alternatives) != 1:
            counts["missing_or_ambiguous"] += 1
        elif normalized(r.original) == normalized(r.alternatives[0]):
            counts["identical"] += 1
        elif previous & marks:
            counts["previous"] += 1
        elif seen & marks:
            counts["duplicate"] += 1
        else:
            first.append([r.key, r.alternatives[0]])
            second.append([r.key, r.original])
            seen.update(marks)
            counts["paired"] += 1
    return first, second, dict(counts)


def view(source, split, stage):
    check(stage in ("first", "second"), "invalid stage")
    items = read(source / f"{split}-{stage}.json")
    audit = read(source / "joins.json")[split]
    check(
        signature(items) == audit[stage] and len(items) == audit["counts"]["paired"], "changed view"
    )
    return [Utterance(k, text) for k, text in items]


def prepare(data, extra, out):
    views = translated(extra)
    previous = set()
    report = {}
    for name in ("train", "validation", "test"):
        block = rows(data, extra, views, name)
        if name == "train":
            folds = assignment(block)
            write(out / "groups.json", folds)
        first, second, counts = align(block, previous)
        check(sum(counts.values()) == len(block), "filter accounting")
        report[name] = dict(first=signature(first), second=signature(second), counts=counts)
        write(out / f"{name}-first.json", first)
        write(out / f"{name}-second.json", second)
        previous.update(*(r.markers() for r in block))
        print(name, len(block), counts)
    write(out / "joins.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "extra", "out"):
        p.add_argument(name, type=Path)
    prepare(**vars(p.parse_args()))
