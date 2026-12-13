"""An explicitly taught form for a previously unanswered structure."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write
from .corpus import archive, gem_rows, locate, target
from .order import structure
from .phrases import clean, render


def lesson(item, text):
    values = [v for _, v in item["slots"]]
    if not values or len(values) > 9:
        return None
    t = target(text, locate(text, values))
    if t["order"] is None or not clean(t["pieces"]):
        return None
    return dict(shape=signature(structure(item)), order=t["order"], pieces=t["pieces"])


def apply(item, record):
    values = [v for _, v in item["slots"]]
    check(record["shape"] == signature(structure(item)), "Beispiel passt nicht zum Auftrag.")
    order = record["order"]
    pieces = record["pieces"]
    check(
        isinstance(order, list)
        and all(type(i) is int for i in order)
        and sorted(order) == list(range(len(values)))
        and isinstance(pieces, list)
        and len(pieces) == len(order) + 1
        and all(isinstance(s, str) for s in pieces)
        and clean(pieces),
        "Defektes Beispiel.",
    )
    text, trace = render(values, order, pieces)
    return dict(origin="lesson", text=text, order=order, trace=trace)


def teaching(group):
    return int(signature(["lesson1901", group]), 16) % 3 == 0


def teach(data, base, study, out):
    inputs = read(base / "test.json.gz")
    doc = read(study / "test_responses.json.gz")
    check(doc["plans"] == signature(inputs), "different plans")
    db = archive(data)
    lessons = {}
    stream = []
    for q, r in zip(inputs, doc["rows"], strict=True):
        f = q["frame"]
        if f["source"] != "sgd":
            continue
        shape = signature(structure(f))
        answer = r["outputs"][r["choice"]]["text"]
        if teaching(q["group"]):
            if not answer and shape not in lessons:
                example = db["test"][int(q["key"].split("/")[-1])]
                check(example["dialog_id"] == q["group"], "wrong dialogue")
                record = lesson(f, example["target"])
                if record:
                    lessons[shape] = dict(
                        record=record, key=q["key"], group=q["group"], slots=f["slots"]
                    )
        else:
            stream.append(dict(key=q["key"], group=q["group"], shape=shape, frame=f, before=answer))
    for row in stream:
        r = lessons.get(row["shape"])
        row["update"] = apply(row["frame"], r["record"]) if r and not row["before"] else None
    save(out / "lesson.json.gz", dict(lessons=lessons, stream=stream))


def assess(data, source, out):
    from .assessment import measures

    bank = read(source / "lesson.json.gz")
    truth = {key: (group, item, t) for key, group, item, t in gem_rows(archive(data), "test", True)}
    rows = bank["stream"]
    records = bank["lessons"]
    check(
        {q["key"] for q in rows} == {k for k, (g, _, _) in truth.items() if not teaching(g)},
        "incomplete split",
    )
    goals = []
    before = []
    after = []
    diff = disjoint = order = kept = 0
    for q in rows:
        group, item, t = truth[q["key"]]
        check(group == q["group"] and item == q["frame"], "frame mismatch")
        goals.append(t)
        before.append(q["before"])
        r = q["update"]
        if r:
            ex = records[q["shape"]]
            check(
                teaching(ex["group"]) and not q["before"] and r == apply(item, ex["record"]),
                "invalid adaptation",
            )
            x = [v.casefold() for _, v in item["slots"]]
            y = [v.casefold() for _, v in ex["slots"]]
            diff += x != y
            disjoint += set(x).isdisjoint(y)
            order += t["order"] == r["order"]
        after.append(r["text"] if r else q["before"])
        kept += bool(q["before"]) and after[-1] == q["before"]
    stats = dict(
        lessons=len(records),
        n=len(rows),
        groups=len({q["group"] for q in rows}),
        kept=kept,
        updates=sum(bool(q["update"]) for q in rows),
        changed_values=diff,
        disjoint=disjoint,
        order=order,
        before=measures(rows, goals, before),
        after=measures(rows, goals, after),
    )
    print(stats)
    write(out / "lesson.json", stats)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in ((teach, "data base study out"), (assess, "data source out")):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
