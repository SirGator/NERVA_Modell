"""Question-only partitions, separate arithmetic lessons and an independent external sample."""

import argparse
import csv
from hashlib import file_digest
import json
from pathlib import Path
import random
import re
from capability_lab.experiment import check, signature
from revision_memory.passages import passage
from revision_memory.reference import run_items
from .reference import select, prompt

SOURCES = {
    "SVAMP.json": "5be77703a6d891ae476d7c082787ad361392aa02453b132516cdd5f4e7934e3e",
    "train.csv": "c761cdc6390a67a285c6c346a2931f61bc8f47430eceaeb123cc3d0263efa821",
}
ITEMS = ("shells", "coins", "pipes", "ribbons", "pears", "boxes", "lamps", "badges")


def source(folder, name):
    f = folder / name
    with f.open("rb") as stream:
        check(
            file_digest(stream, "sha256").hexdigest() == SOURCES[name], "wrong word problem source"
        )
    return f


def clean(s):
    return " ".join(re.sub(r"[^\w]+", " ", s.casefold()).split())


def row(text, question):
    return dict(
        **passage(text),
        question=question,
        key=signature([text, question]),
        uid=signature([text, question]),
        group=signature(clean(text)),
    )


def exam(folder):
    x = [
        row(r["Body"].strip(), r["Question"].strip())
        for r in json.loads(source(folder, "SVAMP.json").read_bytes())
    ]
    check(len(x) == 1000, "missing word problems")
    return x


def labels(folder):
    return [str(r["Answer"]) for r in json.loads(source(folder, "SVAMP.json").read_bytes())]


def canonical(q):
    return clean(q["text"] + " " + q["question"])


def natural(folder):
    avoid = {canonical(q) for q in exam(folder)}
    rows = []
    with source(folder, "train.csv").open(newline="", encoding="utf-8") as f:
        for record in csv.DictReader(f):
            nums = record["Numbers"].split()

            def restore(text):
                return re.sub(
                    r"number(\d+)", lambda m: nums[int(m[1])].removesuffix(".0"), text
                ).strip()

            a, b = restore(record["Body"]), restore(record["Ques"])
            if not a or not b:
                continue
            q = row(a, b)
            if canonical(q) not in avoid:
                rows.append((q, record["Answer"]))
    return rows


def synthetic():
    generator = random.Random(23197)
    for i in range(800):
        n = 3 + 2 * (i % 2)
        names = [
            "R" + chr(97 + v // 26) + chr(97 + v % 26) + "ni"
            for v in generator.sample(range(26 * 26), n)
        ]
        v = generator.sample(range(11, 99), n)
        thing = generator.choice(ITEMS)
        text = " ".join(
            generator.choice(
                ["{} gathered {} {}.", "{} now holds {} {}.", "{} kept {} {}."]
            ).format(*a, thing)
            for a in zip(names, v, strict=True)
        )
        u, w = generator.sample(range(n), 2)
        a, b = names[u], names[w]
        j, k = v[u], v[w]
        for question, answer in [
            (
                generator.choice(
                    [f"How many {thing} does {a} hold?", f"How many {thing} were kept by {a}?"]
                ),
                j,
            ),
            (
                generator.choice(
                    [
                        f"How many {thing} did {a} and {b} gather together?",
                        f"What is the combined total for {a} and {b}?",
                    ]
                ),
                j + k,
            ),
            (
                generator.choice(
                    [
                        f"What is the difference between {a} and {b} in {thing}?",
                        f"How many more {thing} does {a if j > k else b} have than {b if j > k else a}?",
                    ]
                ),
                abs(j - k),
            ),
        ]:
            yield row(text, question), str(answer)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("data", "models", "out"):
        p.add_argument(k, type=Path)
    opt = p.parse_args()
    run_items(select(exam(opt.data), 128), opt.models, opt.out, prompt)
