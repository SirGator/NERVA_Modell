"""Only structured inputs may reach the generator. Teacher alignment is separate."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import re
from zipfile import ZipFile

from capability_lab.experiment import check, save, signature
from continual_reader.corpus import sample

GEM_DIGEST = "abb2af00031152dbead4a75275dc195a576005529cc19b7f942669f5d257ef30"
ACTS = {
    2: "confirm",
    3: "goodbye",
    4: "inform",
    5: "inform_count",
    9: "notify_failure",
    10: "notify_success",
    11: "offer",
    12: "offer_intent",
    13: "request",
    15: "req_more",
}
SOURCES = ("sgd", "de", "en")
PARTS = ("train", "eval", "test")


def frame(source, service, actions, slots):
    return dict(
        source=source,
        service=service,
        actions=sorted(actions),
        slots=sorted(
            ([role, value] for role, value in slots), key=lambda p: (p[0], p[1].casefold(), p[1])
        ),
    )


def schema(item):
    return tuple((key, len(values)) for key, values in buckets(item))


def buckets(item):
    counts = {k: [] for k in item["actions"]}
    for k, v in item["slots"]:
        counts.setdefault(k, []).append(v)
    return sorted(counts.items())


def fields(item):
    return dict(source=item["source"], service=item["service"], basis=buckets(item))


def parse_sgd(row):
    values = []
    silent = []
    for i, k, vs in row["da"]:
        if k == "intent" or any(y.lower() in ("true", "false") for y in vs):
            return None
        name = ACTS[i] + ("." + k if k else "")
        if vs:
            values.extend((name, s) for s in vs)
        else:
            silent.append(name)
    return frame("sgd", row["service"], silent, values) if values else None


def locate(text, values):
    """One injective, nonoverlapping realization. Prefer longer strings and isolated matches."""
    if not values:
        return []
    choices = []
    for value in values:
        if not value:
            return None
        starts = [
            m.start() for m in re.finditer("(?=" + re.escape(value) + ")", text, re.IGNORECASE)
        ]

        def rank(a):
            b = a + len(value)
            return (
                int(a > 0 and text[a - 1].isalnum()) + int(b < len(text) and text[b].isalnum()),
                a,
            )

        choices.append([(a, a + len(value)) for a in sorted(starts, key=rank)])
    idx = sorted(range(len(values)), key=lambda i: (-len(values[i]), i))
    occupied = []
    budget = 5000

    def search(n):
        nonlocal budget
        if n == len(idx):
            return sorted(occupied)
        i = idx[n]
        for a, b in choices[i]:
            budget -= 1
            if budget < 0:
                return None
            if all(b <= c or d <= a for c, d, _ in occupied):
                occupied.append([a, b, i])
                solved = search(n + 1)
                if solved is not None:
                    return solved
                occupied.pop()
        return None

    return search(0)


def target(text, marks):
    if marks is None:
        return dict(text=text, order=None, pieces=None)
    pos = 0
    chunks = []
    for a, b, _ in marks:
        if not pos <= a < b <= len(text):
            return dict(text=text, order=None, pieces=None)
        chunks.append(text[pos:a])
        pos = b
    chunks.append(text[pos:])
    return dict(text=text, order=[i for _, _, i in marks], pieces=chunks)


def sg_example(q):
    return target(q["target"], locate(q["target"], [v for _, v in parse_sgd(q)["slots"]]))


def archive(data):
    with data.open("rb") as f:
        check(file_digest(f, "sha256").hexdigest() == GEM_DIGEST, "different GEM archive")
    with ZipFile(data) as z, z.open("gem_sgd.json") as f:
        return json.load(f)


def gem_rows(db, part, labels):
    block = db["validation" if part == "eval" else part]
    check(len(block) == (164982 if part == "train" else 10000), "split size")
    for j, row in enumerate(block):
        item = parse_sgd(row)
        if item:
            yield f"sgd/{part}/{j}", row["dialog_id"], item, sg_example(row) if labels else None


def mtop_rows(data, lang, part, labels):
    lines, truth = sample(data, lang, part, True)
    for q in lines:
        intent, marks = truth[q.key]
        pairs = [(role, q.fragment(a, b)) for a, b, role in marks]
        item = frame(lang, "mtop", [intent], pairs)
        if not labels:
            yield lang + "/" + part + "/" + q.key, q.group, item, None
            continue
        indices = sorted(
            range(len(pairs)), key=lambda j: (pairs[j][0], pairs[j][1].casefold(), pairs[j][1])
        )
        ranges = [
            [q.offsets[a][0], q.offsets[b - 1][1], indices.index(i)]
            for i, (a, b, _) in enumerate(marks)
        ]
        yield lang + "/" + part + "/" + q.key, q.group, item, target(q.text, ranges)


def block(sgd, mtop, part, labels):
    result = []
    for source in SOURCES:
        records = (
            gem_rows(sgd, part, labels)
            if source == "sgd"
            else mtop_rows(mtop, source, part, labels)
        )
        for key, group, item, teacher in records:
            check(len(item["slots"]) <= 32 and all(v for k, v in item["slots"]), "invalid values")
            row = dict(key=key, group=group, frame=item)
            if labels:
                row["teacher"] = teacher
            result.append(row)
    check(len({q["key"] for q in result}) == len(result), "duplicate item")
    return result


def build(data, mtop, out):
    db = archive(data)
    for part in PARTS:
        rows = block(db, mtop, part, part == "train")
        for source in SOURCES:
            local = [q for q in rows if q["frame"]["source"] == source]
            print(
                part,
                source,
                len(local),
                max(len(q["frame"]["slots"]) for q in local),
                sum(q["teacher"]["order"] is not None for q in local) if part == "train" else "-",
                flush=True,
            )
        save(out / (part + ".json.gz"), rows)


def goals(data, mtop, part, items):
    labelled = block(archive(data), mtop, part, True)
    teachers = [q.pop("teacher") for q in labelled]
    check(signature(labelled) == signature(items), "different inputs")
    return teachers


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "mtop", "out"):
        p.add_argument(key, type=Path)
    build(**vars(p.parse_args()))
