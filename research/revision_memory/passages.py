"""Independent SQuAD 2.0 article folds. Keep test labels in their source until scoring."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import re
import string
from capability_lab.experiment import check, signature, read, save
from corroboration.evaluate import write, read as load

HASHES = dict(
    train="68dcfbb971bd3e96d5b46c7177b16c1a4e7d4bdef19fb204502738552dede002",
    dev="80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8",
)
PARTS = ("initial", "second", "cal", "test")
TOKEN = re.compile(r"\w+|[^\w\s]")
PUNCT = str.maketrans("", "", string.punctuation)
ARTICLES = re.compile(r"\b(?:a|an|the)\b")


def normalized(s):
    return " ".join(ARTICLES.sub(" ", s.lower().translate(PUNCT)).split())


def source(raw, name):
    f = raw / (name + ".json")
    with f.open("rb") as stream:
        check(file_digest(stream, "sha256").hexdigest() == HASHES[name], "unknown SQuAD archive")
    return json.loads(f.read_bytes())["data"]


def passage(text):
    items = list(TOKEN.finditer(text))
    check(items, "empty paragraph")
    return dict(
        text=text, tokens=[m[0] for m in items], offsets=[[m.start(), m.end()] for m in items]
    )


def extract(item, span):
    a, b = span
    offsets = item["offsets"]
    check(0 <= a < b <= len(offsets), "bad token offsets")
    return item["text"][offsets[a][0] : offsets[b - 1][1]]


def targets(q):
    answers = [x for x in q["answers"] if normalized(x["text"])]
    return dict(key=q["id"], present=bool(q["answers"]), answers=answers)


def train_span(q, y):
    # A token-crossing or empty annotation never creates a new token boundary.
    for a in y["answers"]:
        start = a["answer_start"]
        stop = start + len(a["text"])
        check(q["text"][start:stop] == a["text"], "corrupt SQuAD offset")
        ids = [j for j, (u, v) in enumerate(q["offsets"]) if start < v and u < stop]
        if ids:
            span = [ids[0], ids[-1] + 1]
            if normalized(extract(q, span)) == normalized(a["text"]):
                return span
    return None


def build(raw, out):
    articles = sorted(source(raw, "train"), key=lambda a: signature([21002, a["title"]]))
    folds = [articles[:255], articles[255:385], articles[385:], source(raw, "dev")]
    # Remove earlier duplicates, even if an article has another title.
    used = set()
    stats = {}
    seen = set()
    for part, fold in zip(PARTS, folds, strict=True):
        texts = []
        rows = []
        y = []
        dropped = 0
        new = set()
        for article in fold:
            title = signature(article["title"])
            check(title not in seen, "article leak")
            seen.add(title)
            for p in article["paragraphs"]:
                group = signature(" ".join(p["context"].casefold().split()))
                if group in used:
                    check(part != "test", "unexpected overlap with official development")
                    dropped += len(p["qas"])
                    continue
                new.add(group)
                ix = len(texts)
                texts.append(passage(p["context"]))
                for q in p["qas"]:
                    rows.append(
                        dict(key=q["id"], group=group, article=title, ix=ix, question=q["question"])
                    )
                    if part != "test":
                        y.append(targets(q))
        used.update(new)
        data = dict(texts=texts, rows=rows)
        stats[part] = dict(
            n=len(rows),
            articles=len(fold),
            paragraphs=len(texts),
            removed=dropped,
            digest=signature(data),
        )
        save(out / (part + "_x.json.gz"), data)
        if part != "test":
            stats[part].update(labels=signature(y), present=sum(v["present"] for v in y))
            save(out / (part + "_y.json.gz"), y)
        print(part, stats[part], flush=True)
    check(stats["test"]["n"] == 11873, "incomplete test")
    write(out / "passages.json", stats)


def questions(root, part):
    d = read(root / (part + "_x.json.gz"))
    check(signature(d) == load(root / "passages.json")[part]["digest"], "changed inputs")
    rows = [dict(**q, **d["texts"][q["ix"]]) for q in d["rows"]]
    check(len(set(q["key"] for q in rows)) == len(rows), "duplicate id")
    return rows


def answers(root, part, x, raw=None):
    if part == "test":
        check(raw is not None, "test labels unavailable")
        y = [targets(q) for a in source(raw, "dev") for p in a["paragraphs"] for q in p["qas"]]
    else:
        y = read(root / (part + "_y.json.gz"))
        check(signature(y) == load(root / "passages.json")[part]["labels"], "changed answers")
    check([q["key"] for q in x] == [v["key"] for v in y], "unaligned examples")
    return y


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("out", type=Path)
    build(**vars(p.parse_args()))
