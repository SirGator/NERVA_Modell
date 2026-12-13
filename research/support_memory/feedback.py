"""Train the same switch on reader success rather than corpus membership."""

import argparse
from pathlib import Path
from collections import Counter
from capability_lab.experiment import read, save, signature, check
from corroboration.evaluate import write, read as load
from event_memory.network import load_net, save_net
from revision_memory.course import digest
from revision_memory.passages import extract
from .regions import selected, style, combine
from .learning import fit, probe, model_from
from .assessment import comparison, continuous, points
from .corpus import inputs, labels
from .specialist import crossfit_reviews
from .release import score


def signals(a, b):
    return [
        "correct" if v > u else "absent" if v < u else "missed" for u, v in zip(a, b, strict=True)
    ]


def teach(binary, old, data, work, out):
    x = inputs(old, data, "reviews_train")
    y = labels(old, data, "reviews_train", x)
    new, audit = crossfit_reviews(binary, old, x, y)
    check(audit == load(work / "specialist/folds.json")["audit"], "review folds changed")
    old_x = inputs(old, data, "second")
    old_y = labels(old, data, "second", old_x)
    ids = sorted(range(len(old_x)), key=lambda i: signature([22004, old_x[i]["key"]]))[: len(x)]
    xx = [old_x[i] for i in ids] + x
    yy = [old_y[i] for i in ids] + y
    continued = load_net(work / "continued", "continued")
    updated = selected(binary, continued, xx[: len(ids)]) + [t["spans"][0] for t in new]

    def earlier(part, items):
        d = read(work / "old_values" / (part + "_read.json.gz"))
        check(d["digest"] == digest(items), "old ranker order")
        return [v["spans"][0] for v in d["tips"]]

    spans = earlier("second", old_x)
    previous = [spans[i] for i in ids] + earlier("reviews_train", x)

    def evaluate(sp):
        return points([extract(q, s) for q, s in zip(xx, sp, strict=True)], yy)

    first, second = evaluate(previous), evaluate(updated)
    df = read(work / "sensory/frequency.json.gz")
    bits = [style(q, df) for q in xx]
    for i, k in enumerate(("exact", "f1")):
        target = signals([v[i] for v in first], [v[i] for v in second])
        net = fit(binary, "experience", k, bits, target, signature(df))
        save_net(out, k, net)
        print(k, Counter(target), flush=True)
    save(
        out / "course.json.gz",
        dict(ids=digest(xx), old=first, new=second, previous=previous, updated=updated),
    )


def switch(binary, old, data, work, out):
    df = read(work / "sensory/frequency.json.gz")
    for part in ("test", "reviews"):
        x = inputs(old, data, part)
        codes = [style(q, df) for q in x]
        doc = read(work / "regions" / (part + "_regions.json.gz"))
        check(doc["digest"] == digest(x), "misordered routes")
        decision = {}
        for k in ("exact", "f1"):
            m = model_from(out, k, "experience", signature(df))
            decision[k] = [score(v) for v in probe(binary, m, codes)]
        save(
            out / (part + "_switch.json.gz"),
            dict(digest=digest(x), source=signature(doc), decision=decision),
        )


def grade(old, data, work, raw, squad, out):
    stats = {}
    for part in ("test", "reviews"):
        x = inputs(old, data, part)
        doc = read(work / "regions" / (part + "_regions.json.gz"))
        frozen = read(out / (part + "_switch.json.gz"))
        check(
            frozen["digest"] == digest(x) and frozen["source"] == signature(doc), "changed regions"
        )
        y = labels(old, data, part, x, raw, squad)
        ids = [i for i, g in enumerate(y) if g["present"]]
        groups = [x[i].get("article", x[i]["group"]) for i in ids]

        def metric(sp):
            return points([extract(x[i], sp[i]) for i in ids], [y[i] for i in ids])

        before = metric(doc["spans"]["continued_gate"])
        stats[part] = {}
        for k, d in frozen["decision"].items():
            chosen = combine(doc["spans"]["original"], doc["spans"]["continued"], d)
            after = metric(chosen)
            stats[part][k] = dict(
                n=len(ids),
                correct=sum(h for h, _ in after),
                f1=sum(f for _, f in after) / len(ids),
                take=sum(v > 0 for v in d),
                changes=sum((u > 0) != (v > 0) for u, v in zip(d, doc["margins"], strict=True)),
                compared=comparison([v[0] for v in after], [v[0] for v in before], groups),
                interval=continuous(after, before, groups),
            )
            print(part, k, stats[part][k], flush=True)
    write(out / "feedback.json", stats)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, args in [
        (teach, "binary old data work out"),
        (switch, "binary old data work out"),
        (grade, "old data work raw squad out"),
    ]:
        s = sub.add_parser(fn.__name__)
        s.set_defaults(run=fn)
        for k in args.split():
            s.add_argument(k, type=Path)
    args = vars(p.parse_args())
    args.pop("run")(**args)
