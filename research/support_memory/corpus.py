"""Input-only test views, with labels reconstructed separately after prediction."""

import argparse
from collections import defaultdict
import csv
from hashlib import file_digest
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from event_memory.network import words
from revision_memory.passages import passage, normalized, questions, answers

HASHES = {
    "subjqa.zip": "f3d58fd04c698fccb326b7ea4ea93098cc2186a3925f4bbad9b538ed7acc72db",
    "test.parquet": "eb309da359eda13c4a68fcd0dbff5cc7fc4b73d8fda2585d162606dc035b9c48",
    "train.parquet": "55e3c86de5f7922f68320e8a7f527a854e6add14f9e5f72b9cca97efcdc915ea",
}
DOMAINS = ("books", "electronics", "grocery", "movies", "restaurants", "tripadvisor")
OLD = ("second", "cal", "test")
NEW = ("reviews", "wiki")


def verified(root, name):
    f = root / name
    with f.open("rb") as stream:
        check(file_digest(stream, "sha256").hexdigest() == HASHES[name], "unexpected corpus")
    return f


def identity(s):
    return signature(" ".join(s.casefold().split()))


def clean_review(text):
    # SubjQA appends a selectable sentinel to both kinds of reviews.
    # Never present that corpus identifier, including when learning the route.
    clean = text.rstrip().removesuffix(" ANSWERNOTFOUND").rstrip()
    check("ANSWERNOTFOUND" not in clean, "unexpected sentinel position")
    return clean


def clipped(text):
    item = passage(text)
    cut = len(item["tokens"]) > 1024
    if cut:
        item = passage(text[: item["offsets"][1023][1]])
    return dict(**item, clipped=cut)


def reviews(root, part, truth=False):
    data = {}
    votes = defaultdict(list)
    with ZipFile(verified(root, "subjqa.zip")) as z:
        for domain in DOMAINS:
            name = f"SubjQA-master/SubjQA/{domain}/splits/{part}.csv"
            with z.open(name) as f:
                for v in csv.DictReader(TextIOWrapper(f, encoding="utf-8")):
                    s, q = v["review"], v["question"]
                    # Preserve the pre-existing sample IDs across the audit.
                    key = signature([s, q])
                    if key not in data:
                        s = clean_review(s)
                        data[key] = dict(
                            **clipped(s), question=q, key=key, domain=domain, group=identity(s)
                        )
                    if truth:
                        a = v["human_ans_spans"].strip()
                        votes[key].append(clean_review(a) if a != "ANSWERNOTFOUND" else "")
    if truth:
        return [references(k, votes[k]) for k in data]
    return list(data.values())


def references(k, votes):
    valid = [s for s in votes if normalized(s)]
    return dict(
        key=k,
        present=bool(valid),
        votes=len(votes),
        yes=len(valid),
        answers=[dict(text=v) for v in dict.fromkeys(valid)],
    )


def wiki(root, part, truth=False):
    import pyarrow.parquet as pq

    cols = ["question_id", "question", "document_title", "answer"]
    rows = pq.read_table(
        verified(root, part + ".parquet"), columns=cols + (["label"] if truth else [])
    ).to_pylist()
    result = []
    for i, r in enumerate(rows):
        key = signature([i, *[r[c] for c in cols]])
        if truth:
            check(r["label"] in (0, 1), "unexpected sentence label")
            result.append(dict(key=key, present=bool(r["label"])))
        else:
            result.append(
                dict(
                    **clipped(r["answer"]),
                    question=r["question"],
                    key=key,
                    group=r["question_id"],
                    title=identity(r["document_title"]),
                )
            )
    return result


def mask(name, train, test):
    if name == "reviews":
        texts = {v["group"] for v in test}
        return [i for i, v in enumerate(train) if v["group"] not in texts]
    titles = {v["title"] for v in test}
    queries = {identity(v["question"]) for v in test}
    return [
        i
        for i, v in enumerate(train)
        if v["title"] not in titles and identity(v["question"]) not in queries
    ]


def build(raw, out):
    log = {}
    for name, get in zip(NEW, (reviews, wiki), strict=True):
        test = get(raw, "test")
        train = get(raw, "train")
        ids = mask(name, train, test)
        y = get(raw, "train", True)
        yy = [y[i] for i in ids]
        save(out / (name + "_train_y.json.gz"), yy)
        for tag, x in [(name, test), (name + "_train", [train[i] for i in ids])]:
            check(len(set(v["key"] for v in x)) == len(x), "duplicate input")
            check(all(0 < len(words(v["question"])) <= 64 for v in x), "question too long")
            save(out / (tag + "_x.json.gz"), x)
            info = dict(
                n=len(x),
                groups=len(set(v["group"] for v in x)),
                clipped=sum(v["clipped"] for v in x),
                digest=signature(x),
            )
            if tag != name:
                info.update(removed=len(train) - len(x), targets=signature(yy))
            log[tag] = info
            print(tag, info, flush=True)
    write(out / "corpora.json", log)


def inputs(old, data, part):
    if part in OLD:
        return questions(old / "data", part)
    x = read(data / (part + "_x.json.gz"))
    check(signature(x) == load(data / "corpora.json")[part]["digest"], "input digest")
    return x


def labels(old, data, part, x, raw=None, squad=None):
    if part in OLD:
        y = answers(old / "data", part, x, squad)
    elif part in NEW:
        check(raw is not None, "test needs raw source")
        y = (wiki if part == "wiki" else reviews)(raw, "test", True)
    else:
        y = read(data / (part + "_y.json.gz"))
        check(signature(y) == load(data / "corpora.json")[part]["targets"], "training targets")
    check([q["key"] for q in x] == [a["key"] for a in y], "unaligned keys")
    return y


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("out", type=Path)
    build(**vars(p.parse_args()))
