"""Check held-out use of demonstrations and a wrong-binding negative control."""

import argparse
from pathlib import Path
import re
from collections import Counter

from capability_lab.experiment import check, read, signature
from corroboration.evaluate import write
from .assessment import measures, emitted
from .corpus import archive, gem_rows
from .lesson import apply, lesson, teaching


def duplicate(ex):
    return any(
        re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", s, re.I)
        for _, v in ex["slots"]
        for s in ex["record"]["pieces"]
    )


def rotate(order):
    return order[1:] + order[:1]


def verify(data, source, out):
    bank = read(source / "lesson.json.gz")
    truth = {key: (group, item, t) for key, group, item, t in gem_rows(archive(data), "test", True)}
    seen = set()
    used = Counter()
    blocked = Counter()
    updates = []
    examples = bank["lessons"]
    for shape, ex in examples.items():
        group, item, t = truth[ex["key"]]
        check(
            group == ex["group"]
            and teaching(group)
            and ex["slots"] == item["slots"]
            and ex["record"] == lesson(item, t["text"])
            and ex["record"]["shape"] == shape,
            "course leak",
        )
    subset = []
    good = []
    wrong = []
    refs = []
    for q in bank["stream"]:
        if not q["update"]:
            continue
        updates.append(q)
        group, f, t = truth[q["key"]]
        ex = examples[q["shape"]]
        check(
            group == q["group"]
            and not teaching(group)
            and q["frame"] == f
            and not q["before"]
            and q["update"] == apply(f, ex["record"]),
            "wrong case",
        )
        emitted(q["update"], f, ex["record"]["order"])
        used[q["shape"]] += 1
        if duplicate(ex):
            blocked[q["shape"]] += 1
        roles, values = zip(*f["slots"], strict=True)
        if (
            len(roles) < 2
            or len(set(roles)) != len(roles)
            or len({v.casefold() for v in values}) != len(roles)
        ):
            continue
        record = ex["record"]
        alt = apply(f, dict(record, order=rotate(record["order"])))
        check(alt["text"] != q["update"]["text"], "invisible rotation")
        emitted(alt, f, rotate(record["order"]))
        subset.append(q)
        refs.append(t)
        good.append(q["update"]["text"])
        wrong.append(alt["text"])
    cards = []
    for q in sorted(updates, key=lambda q: signature(["audit1901", q["key"]])):
        if q["group"] in seen:
            continue
        seen.add(q["group"])
        cards.append(dict(frame=q["frame"], text=q["update"]["text"]))
        if len(cards) == 20:
            break
    write(out / "audit_sample.json", cards)
    stats = dict(
        used=len(used),
        examples=len(examples),
        services=len({q["frame"]["service"] for q in updates}),
        repeats=sum(map(duplicate, examples.values())),
        affected=sum(blocked.values()),
        sample=signature(cards),
        normal=measures(subset, refs, good),
        rotated=measures(subset, refs, wrong),
    )
    write(out / "audit.json", stats)
    print(stats)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "source", "out"):
        p.add_argument(name, type=Path)
    verify(**vars(p.parse_args()))
