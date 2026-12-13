"""Remove shared sentences before evaluating free-form English QAMR questions."""

import argparse
from collections import Counter
from hashlib import file_digest
from pathlib import Path
from capability_lab.experiment import check, save, signature
from corroboration.evaluate import write
from .corpus import source, verify

HASHES = {
    "train": "24239718e759523a7d1138583361ed35180177ab0b04f63b5911c2bf6a04ffd9",
    "dev": "d507f22b1348324ad3d5c9208308e49e91d409222c080eb6d224a8ecab4bfb93",
    "test": "c065e2e28551ae2eb94994c928de18cfb6ae1425ec3ed975e45607265f54eff4",
    "wiki-sentences": "2e90fd8d8014ec2ade69148ff2187c26684366dbd3d6f8ad6bb6bf1ba1f04ea9",
}


def table(path, name):
    f = path / (name + ".tsv")
    with f.open("rb") as stream:
        check(file_digest(stream, "sha256").hexdigest() == HASHES[name], "changed QAMR data")
    for line in f.read_text(encoding="utf-8").splitlines():
        yield line.split("\t")


def answer(row):
    check(len(row) == 9, "QAMR columns")
    counter = Counter(tuple(map(int, x.split(":")[-1].split())) for x in row[6:])
    ids, n = counter.most_common(1)[0]
    if n >= 2 and ids and list(ids) == list(range(min(ids), max(ids) + 1)):
        return [min(ids), max(ids) + 1]
    return None


def key(words):
    return signature([w.casefold() for w in words])


def build(bank, gs, archive, out):
    verify(bank, "bank")
    verify(gs, "gs")
    forbidden = set()
    for part in ("train", "dev", "test", "gs"):
        forbidden.update(
            key(q["sentenceTokens"]) for q in source(gs if part == "gs" else bank, part)
        )
    sentences = {k: v.split() for k, v in table(archive, "wiki-sentences")}
    keys = {k: key(s) for k, s in sentences.items()}
    report = {}
    for part in ("train", "dev", "test"):
        stats = Counter()
        x = []
        y = []
        groups = set()
        for i, row in enumerate(table(archive, part)):
            stats["all"] += 1
            g = keys[row[0]]
            groups.add(g)
            span = answer(row)
            if span is None:
                continue
            stats["majority"] += 1
            if g in forbidden:
                stats["overlap"] += 1
                continue
            tokens = sentences[row[0]]
            check(span[1] <= len(tokens), "bad answer")
            x.append(
                dict(
                    key=signature([part, row[0], i]),
                    tokens=tokens,
                    question=row[5].strip(),
                    group=g,
                )
            )
            y.append(span)
        stats.update(kept=len(x), groups=len({q["group"] for q in x}))
        forbidden.update(groups)
        digest = signature(x)
        save(out / (part + "_inputs.json.gz"), x)
        save(out / (part + "_targets.json.gz"), dict(digest=digest, spans=y))
        report[part] = dict(inputs=digest, spans=signature(y), stats=stats)
        print(part, stats)
    write(out / "corpus.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("bank", "gs", "archive", "out"):
        p.add_argument(name, type=Path)
    build(**vars(p.parse_args()))
