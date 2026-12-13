"""Keep DROP answer keys separate from questions and remove overlapping texts."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
from zipfile import ZipFile
from capability_lab.experiment import check, signature, read, save
from corroboration.evaluate import write
from event_memory.network import words
from revision_memory.passages import passage

HASH = dict(
    drop="39d2278a29fd729de301b111a45f434c24834f40df8f4ff116d864589e3249d6",
    contrast="ea1cfd038e38f8f300675b3680fe7d33793343afd2044b15e80449c80e84049e",
)
EXAMS = ("dev", "contrast")
PARTS = (*EXAMS, "train")


def archive(raw, part):
    check(part in PARTS, "unknown partition")
    name = "contrast" if part == "contrast" else "drop"
    path = raw / ("contrast.json" if name == "contrast" else "drop.zip")
    with path.open("rb") as f:
        check(file_digest(f, "sha256").hexdigest() == HASH[name], "unknown archive")
    if part == "contrast":
        return json.loads(path.read_bytes())
    with ZipFile(path) as z:
        return json.loads(z.read("drop_dataset/drop_dataset_" + part + ".json"))


def article_id(text):
    return signature(" ".join(text.casefold().split()))


def answers(a):
    if a.get("number"):
        return [str(a["number"])]
    if a.get("spans"):
        return a["spans"]
    date = a["date"]
    return [" ".join(date[k] for k in ("day", "month", "year")).strip()]


def keys(q):
    return [
        s
        for a in [q["answer"], *(q.get("validated_answers") or [])]
        if (s := answers(a))[0].strip()
    ]


def shorten(s):
    p = passage(s)
    if len(p["tokens"]) > 1024:
        return passage(s[: p["offsets"][1023][1]]), True
    return p, False


def build(raw, out):
    reserved = set()
    stats = {}
    for part in PARTS:
        texts = []
        rows = []
        y = []
        groups = set()
        clipped = long = removed = 0
        for article, d in archive(raw, part).items():
            group = article_id(d["passage"])
            p, cut = shorten(d["passage"])
            short = article_id(p["text"])
            if part == "train" and ({group, short} & reserved):
                removed += len(d["qa_pairs"])
                continue
            if part in EXAMS:
                reserved.update([group, short])
            clipped += cut
            groups.add(short)
            i = len(texts)
            texts.append(p)
            for q in d["qa_pairs"]:
                ask = q["question"].strip()
                if len(words(ask)) > 64:
                    ask = " ".join(words(ask)[:64])
                    long += 1
                check(words(ask), "empty question")
                uid = q["query_id"]
                row = dict(
                    key=signature([article, len(rows), uid]),
                    group=short,
                    ix=i,
                    question=ask,
                    uid=uid,
                )
                rows.append(row)
                if part == "train":
                    y.append(dict(key=row["key"], answers=keys(q)))
        if part == "train":
            save(out / "targets.json.gz", y)
        stats[part] = dict(
            n=len(rows),
            passages=len(texts),
            groups=len(groups),
            clipped=clipped,
            long_questions=long,
            removed=removed,
            duplicates=len(rows) - len({v["uid"] for v in rows}),
            digest=signature([rows, texts]),
        )
        print(part, stats[part], flush=True)
        save(out / (part + ".json.gz"), dict(rows=rows, texts=texts))
    write(out / "corpus.json", stats)


def questions(data, part):
    doc = read(data / (part + ".json.gz"))
    return [dict(**q, **doc["texts"][q["ix"]]) for q in doc["rows"]]


def fingerprint(x):
    return signature([(q["key"], q["group"], q["question"]) for q in x])


def targets(data, x):
    y = read(data / "targets.json.gz")
    check([r["key"] for r in x] == [v["key"] for v in y], "misaligned training keys")
    return [r["answers"] for r in y]


def exam(raw, part, x):
    check(part in EXAMS, "not an evaluation")
    gold = [q for d in archive(raw, part).values() for q in d["qa_pairs"]]
    check([v["uid"] for v in x] == [q["query_id"] for q in gold], "misaligned evaluation keys")
    return [keys(q) for q in gold]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("raw", "out"):
        p.add_argument(n, type=Path)
    build(**vars(p.parse_args()))
