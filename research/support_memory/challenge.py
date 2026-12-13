"""Evaluate the effect of the reference instruction on another set of reviews."""

import argparse
from pathlib import Path
from capability_lab.experiment import signature, check
from revision_memory.reference import prompt, run_items
from .corpus import DOMAINS, inputs, labels, identity
from .reference import open_sample


def challenge(data):
    first = open_sample(data)
    history = inputs(None, data, "reviews_train")
    seen = {q["group"] for q in first}
    known = {identity(q["question"]) for q in history + first}
    rows = inputs(None, data, "reviews")
    result = []
    for domain in DOMAINS:
        group = []
        for q in sorted(
            (q for q in rows if q["domain"] == domain), key=lambda v: signature([22031, v["key"]])
        ):
            if (
                q["group"] in seen
                or identity(q["question"]) in known
                or len(prompt(q).encode()) > 2240
            ):
                continue
            group.append(q)
            seen.add(q["group"])
            if len(group) == 20:
                break
        check(len(group) == 20, "insufficient review questions")
        result.extend(group)
    return result


def examples(data):
    rows = inputs(None, data, "reviews_train")
    y = labels(None, data, "reviews_train", rows)
    pairs = sorted(zip(rows, y, strict=True), key=lambda pair: signature([22032, pair[0]["key"]]))
    heads = {}
    used = set()
    for domain in DOMAINS:
        head = (
            "Answer questions about reviews. A subjective description or opinion counts as an answer. "
            "Copy only the shortest complete answering phrase from the review, exactly as written. "
            "When no answer is supported, output NO_ANSWER. Follow the examples.\n"
        )
        for positive in (True, False, True):
            for q, a in pairs:
                if q["domain"] != domain or q["group"] in used or len(q["text"].encode()) > 295:
                    continue
                if positive:
                    if a["yes"] != a["votes"]:
                        continue
                    text = a["answers"][0]["text"]
                    if text not in q["text"] or len(text.encode()) > 100:
                        continue
                else:
                    if a["yes"]:
                        continue
                    text = "NO_ANSWER"
                head += ask(q) + " " + text + "\n"
                used.add(q["group"])
                break
            else:
                raise ValueError("incomplete demonstrations")
        heads[domain] = head
    return lambda v: heads[v["domain"]] + ask(v)


def ask(q):
    return "Review: " + q["text"] + "\nQuestion: " + q["question"] + "\nAnswer:"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "models", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--examples", action="store_true")
    args = p.parse_args()
    items = challenge(args.data)
    render = examples(args.data) if args.examples else prompt
    check(max(len(render(q).encode()) for q in items) <= 3800, "context budget")
    run_items(items, args.models, args.out, render)
