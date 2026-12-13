"""Pin MzsRE, isolate learning, development and test, and separate labels from input."""

import argparse
from collections import defaultdict
from pathlib import Path
import time

import numpy as np
from passage_memory import corpus as c
from document_memory import corpus as files
from . import encoding as enc


REV = "f0db8725c75742f8f113d8483f8b791ce6c329e1"
TARGET = "8dd490b2f562254c7d1a576652402ee07ba8bb12c0749907560ebd1c04500fe5"
EXTRA = "c5e5a9f6286f6682798cb26495cf60218bef373b21d122e93e35ee0f64f0ed44"
SPLITS = ("fit", "dev", "test")


def load(path):
    c.verify(path, TARGET)
    rows = [r["de"] for r in files.read(path)]
    c.check(len(rows) == 743, "wrong dataset")
    grouped = defaultdict(list)
    for row in rows:
        grouped[enc.key(row["loc"])].append(row)
    bins = {s: [] for s in SPLITS}
    for group in sorted(grouped, key=lambda k: c.digest("NERVA-9401-" + k)):
        for s, limit in zip(SPLITS, (128, 64, 743), strict=True):
            if len(bins[s]) + len(grouped[group]) <= limit:
                bins[s].extend(grouped[group])
                break
    c.check(list(map(len, bins.values())) == [128, 64, 551], "unexpected split sizes")
    seen = set()
    for part in bins.values():
        q = {enc.key(v) for row in part for v in strings(row)}
        c.check(q.isdisjoint(seen), "question reused across splits")
        seen.update(q)
    return bins


def strings(row):
    return [row["src"], row["rephrase"], row["loc"], row["portability"]["New Question"]]


def clutter(path):
    c.verify(path, EXTRA)
    seen = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) == 2 and all(s.strip() for s in parts) and enc.WORD.search(parts[0]):
            q, a = parts
            seen.setdefault(enc.key(q), enc.answer(a))
    c.check(len(seen) >= 9000, "too few distinct questions")
    return list(seen.items())[:9000]


def prepare(path, extra, out):
    splits = load(path)
    neighbors = clutter(extra)
    words = {enc.key(s) for part in splits.values() for row in part for s in strings(row)}
    c.check(words.isdisjoint(k for k, _ in neighbors), "distractor collides with evaluation")
    keys = sorted(words | {k for k, _ in neighbors})
    files.write(out / "keys.json", keys)
    numbers = {k: i for i, k in enumerate(keys)}
    files.write(out / "extra.json", [[numbers[k], a] for k, a in neighbors])
    for name, part in splits.items():
        questions, lessons, gold = [], [], []
        for j, r in enumerate(part):
            a, b, local, p = [numbers[enc.key(q)] for q in strings(r)]
            lessons.append([a, enc.answer(r["alt"])])
            for role, idx in [
                ("self", a),
                ("same" if b == a else "changed", b),
                ("unrelated", local),
                ("related", p),
            ]:
                questions.append(idx)
                gold.append([j, role])
        # Mix roles so the input index never indicates the requested output.
        order = sorted(range(len(gold)), key=lambda i: c.digest(f"9402-{name}-{i}"))
        files.write(
            out / (name + "-inputs.json"),
            dict(lessons=lessons, queries=[questions[i] for i in order]),
        )
        files.write(out / (name + "-labels.json"), [gold[i] for i in order])
        print(name, len(part), sum(v[1] == "changed" for v in gold), flush=True)


def embed(folder, representation):
    keys = files.read(folder / "keys.json")
    model = enc.Encoder(representation)
    vectors = []
    start = time.perf_counter()
    for i, k in enumerate(keys, 1):
        vectors.append(model(k))
        if i % 1000 == 0 or i == len(keys):
            print("vectors", i, len(keys), round(time.perf_counter() - start, 1), flush=True)
    data = np.stack(vectors)
    enc.valid(data)
    with (folder / "vectors.npy").open("xb") as f:
        np.save(f, data, allow_pickle=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("path", "extra", "out", "representation"):
        p.add_argument(name, type=Path)
    opt = p.parse_args()
    prepare(opt.path, opt.extra, opt.out)
    embed(opt.out, opt.representation)
