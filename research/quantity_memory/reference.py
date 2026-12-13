"""Preselected local single-question controls for copying and calculation."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, signature
from revision_memory.reference import run_items
from .corpus import EXAMS, questions

TASK = (
    "Answer the question using the given paragraph. You may need to count, compare numbers, "
    "or do arithmetic. Return only the final answer. For a number write its digits, for text "
    "copy the shortest complete answer. Put separate answers on separate lines. No explanation."
)


def prompt(q):
    return TASK + "\nParagraph: " + q["text"] + "\nQuestion: " + q["question"] + "\nAnswer:"


def select(x, limit):
    first = {}
    for q in x:
        first.setdefault(q["uid"], q)
    rows = []
    seen = set()
    for q in sorted(first.values(), key=lambda v: signature([23023, v["key"]])):
        if len(prompt(q).encode()) <= 3400 and q["group"] not in seen:
            rows.append(q)
            seen.add(q["group"])
            if len(rows) == limit:
                break
    check(len(rows) == limit, "insufficient passages")
    return rows


def sample(data):
    return [
        q
        for part, n in zip(EXAMS, [192, 64], strict=True)
        for q in select(questions(data, part), n)
    ]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "models", "out"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    run_items(sample(a.data), a.models, a.out, prompt)
