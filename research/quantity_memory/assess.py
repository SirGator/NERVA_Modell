"""Evaluate already selected answers. Held-out labels never enter the learners."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, signature, save, read
from corroboration.evaluate import write, read as load
from event_memory.audit import paired
from revision_memory.reference import verify, OPTIONS, DIGEST
from role_feedback.assessment import paired as resample
from .candidates import OPS, render, quantities
from .corpus import EXAMS, questions, exam, fingerprint
from .metric import grade, valid, normalize, numeric
from .predict import READ, NUM, CALC, GROUNDED, winner, restore
from .reference import sample, prompt


def reference(other, items):
    cfg = load(other / "settings.json")
    check(
        cfg["items"] == signature(items) and cfg["options"] == OPTIONS and cfg["digest"] == DIGEST,
        "reference configuration changed",
    )
    raw = [verify(q, load(other / f"{i:04d}.json"), prompt) for i, q in enumerate(items)]
    check(raw == load(other / "qwen.json"), "reference sequence changed")
    return [[s.strip() for s in a.splitlines() if s.strip()] for a in raw]


def stats(pts):
    return dict(
        n=len(pts),
        exact=sum(h for h, _ in pts),
        f1=sum(f for _, f in pts) / len(pts) if pts else 0.0,
    )


def counts(hits):
    return dict(n=len(hits), exact=sum(hits))


def choice(q, r, f, y):
    main = winner(r)
    options = dict(
        original=r["original"],
        adapted=r["adapted"],
        fixed=winner(f)["answer"],
        text=winner(r, READ)["answer"],
        numeric=winner(r, NUM)["answer"],
        grounded=winner(r, GROUNDED)["answer"],
        latent=main["answer"],
    )
    for k in ("original", "adapted", "digest"):
        check(r[k] == f[k], "different proposal sets")
    marks = {k: grade([v], y) for k, v in options.items()}
    keys = valid(y)
    paths = [k for k, t, _ in r["sequence"] if normalize(t) in keys]
    seen = {normalize(render(v)) for _, _, v in quantities(q)}
    novel = bool(y) and all(
        len(a) == 1 and numeric(normalize(a[0])) is not None and normalize(a[0]) not in seen
        for a in y
    )
    return dict(
        group=q["group"],
        uid=q["uid"],
        marks=marks,
        answers=options,
        op=main["op"],
        good=len(paths),
        kinds=sorted(set(paths)),
        novel=novel,
    )


def branch(rows):
    # A branch may still select its own operands per question. Only the binary switch is shared.
    result = Counter()
    groups = defaultdict(Counter)
    for r in rows:
        a, b = [r["marks"][k][0] for k in ("text", "numeric")]
        h = r["marks"]["latent"][0]
        check(h == (a if r["op"] in READ else b), "inconsistent selection")
        g = groups[r["group"]]
        g["actual"] += h
        g["read"] += a
        g["numeric"] += b
        g["both"] += a * b
        g["possible"] += max(a, b)
        g["n"] += 1
        g["numbers"] += int(r["op"] in NUM)
    for g in groups.values():
        loss = min(g["read"], g["numeric"]) - g["both"]
        g["shared"] = max(g["read"], g["numeric"])
        check(g["shared"] + loss == g["possible"], "wrong information bound")
        result["conflict"] += int(loss > 0)
        result["minimum_loss"] += loss
        result["switches"] += int(0 < g["numbers"] < g["n"])
        result.update(g)
    result["groups"] = len(groups)
    return dict(result)


def compare(rows):
    summary = {k: stats([r["marks"][k] for r in rows]) for k in rows[0]["answers"]}

    def vector(k):
        return np.asarray([[r["marks"][k][0]] for r in rows], dtype=np.int64)

    by_text = [r["group"] for r in rows]
    for k in summary:
        if k != "latent":
            summary[k]["against"] = resample(vector("latent"), vector(k), by_text)

    def main(r):
        return r["marks"]["latent"][0]

    ops = {k: counts([main(r) for r in rows if r["op"] == i]) for i, k in enumerate(OPS)}
    sets = {}
    for name, pred in (
        ("novel", lambda r: r["novel"]),
        ("numeric_necessary", lambda r: bool(r["kinds"]) and min(r["kinds"]) >= 2),
        ("one", lambda r: r["good"] == 1),
        ("multiple", lambda r: r["good"] > 1),
        ("several_kinds", lambda r: len(r["kinds"]) > 1),
        ("calculation_only", lambda r: bool(r["kinds"]) and set(r["kinds"]) <= set(CALC)),
    ):
        sets[name] = {k: counts([r["marks"][k][0] for r in rows if pred(r)]) for k in summary}
    return dict(
        stats=summary,
        branch=branch(rows),
        op=ops,
        sets=sets,
        reachable=sum(r["good"] > 0 for r in rows),
        calculations=counts([main(r) for r in rows if r["op"] in CALC]),
    )


def families(rows):
    family = defaultdict(list)
    for r in rows:
        family[r["uid"].rsplit("_", 1)[0]].append(r)
    return dict(
        families=len(family),
        multiple=sum(len(rr) > 1 for rr in family.values()),
        complete={
            k: sum(all(r["marks"][k][0] for r in rr) for rr in family.values() if len(rr) > 1)
            for k in rows[0]["answers"]
        },
    )


def run(raw, data, latent, fixed, part, out):
    x = questions(data, part)
    a = restore(latent, part, "latent", x)
    b = restore(fixed, part, "fixed", x)
    y = exam(raw, part, x)
    rows = [choice(*t) for t in zip(x, a, b, y, strict=True)]
    result = compare(rows)
    if part == "contrast":
        result["siblings"] = families(rows)
    write(out / (part + "_answers.json"), {r["uid"]: r["answers"]["latent"] for r in rows})
    write(out / (part + "_stats.json"), result)
    save(out / (part + "_graded.json.gz"), dict(digest=fingerprint(x), rows=rows))
    print(part, result["stats"]["latent"], result["branch"], flush=True)


def controls(raw, data, grades, other, out):
    items = sample(data)
    lookup = {q["key"]: a for q, a in zip(items, reference(other, items), strict=True)}
    report = {}
    for part in EXAMS:
        x = questions(data, part)
        y = exam(raw, part, x)
        doc = read(grades / (part + "_graded.json.gz"))
        check(doc["digest"] == fingerprint(x), "mismatched evaluation")
        inds = [i for i, q in enumerate(x) if q["key"] in lookup]
        ref = [grade(lookup[x[i]["key"]], y[i]) for i in inds]
        local = {
            k: [doc["rows"][i]["marks"][k] for i in inds] for k in ("adapted", "latent", "grounded")
        }
        local["qwen"] = ref
        report[part] = dict(
            stats={k: stats(v) for k, v in local.items()},
            multi=sum(len(lookup[x[i]["key"]]) > 1 for i in inds),
            truncated=sum(lookup[x[i]["key"]] == ["[TRUNCATED]"] for i in inds),
            paired=paired([h == 1 for h, _ in local["latent"]], [h == 1 for h, _ in ref]),
        )
    write(out / "control.json", report)
    print(report, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, args in [
        (run, "raw data latent fixed part out"),
        (controls, "raw data grades other out"),
    ]:
        s = sub.add_parser(fn.__name__)
        s.set_defaults(run=fn)
        for k in args.split():
            s.add_argument(k, type=str if k == "part" else Path)
    a = vars(p.parse_args())
    a.pop("run")(**a)
