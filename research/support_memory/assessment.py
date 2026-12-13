"""Paired evaluations of already stored release, retrieval and routing decisions."""

import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, read, signature, save
from corroboration.evaluate import write, read as load
from revision_memory.assessment import text_score
from revision_memory.course import digest
from revision_memory.passages import extract
from revision_memory import reference
from role_feedback.assessment import paired
from .corpus import labels
from .decide import validate
from .readers import restore
from .reference import open_sample
from .regions import combine


def comparison(a, b, groups):
    return paired(
        np.asarray(a, dtype=np.int64)[:, None], np.asarray(b, dtype=np.int64)[:, None], groups
    )


def points(guesses, y):
    # A nonempty output on an unanswerable item is always an error,
    # including punctuation-only or article-only answers.
    return [text_score(q, g) if g["present"] else (0, 0.0) for q, g in zip(guesses, y, strict=True)]


def marks(score, present, mask):
    return [h if m else int(not p) for (h, _), p, m in zip(score, present, mask, strict=True)]


def summary(score, present, mask):
    right = wrong = unfounded = refused = 0
    f1 = 0.0
    for (h, f), pos, passed in zip(score, present, mask, strict=True):
        if passed:
            right += int(pos and h)
            wrong += int(pos and not h)
            unfounded += int(not pos)
            f1 += f
        elif not pos:
            refused += 1
            f1 += 1
    n = len(present)
    check(right + refused == sum(marks(score, present, mask)), "incorrect payoff")
    return dict(
        n=n,
        emitted=sum(mask),
        right=right,
        wrong=wrong,
        unsupported=unfounded,
        refused=refused,
        utility=right - unfounded,
        exact=right + refused,
        f1=f1 / n,
    )


def matched(score, present, masks, groups):
    tables = {}
    for name, rules in masks.items():
        stats = {k: summary(score, present, m) for k, m in rules.items()}
        if name != "single":
            check(len({v["emitted"] for v in stats.values()}) == 1, "unequal amounts")
        base = marks(score, present, rules["evidence"])
        for k in ("selected", "first", "adapted", "context", "internal"):
            if k in rules:
                stats[k]["paired"] = comparison(marks(score, present, rules[k]), base, groups)
        for k in ("clamped", "first", "useful"):
            if k in rules:
                stats["selected"]["versus_" + k] = comparison(
                    marks(score, present, rules["selected"]),
                    marks(score, present, rules[k]),
                    groups,
                )
        tables[name] = stats
    return tables


def sentence_rank(x, y, values):
    groups = defaultdict(list)
    for i, q in enumerate(x):
        groups[q["group"]].append(i)
    for ids in groups.values():
        check(len({x[i]["question"] for i in ids}) == 1, "different questions grouped")
    valid = [ids for ids in groups.values() if any(y[i]["present"] for i in ids)]
    check(valid, "no positive questions")
    stats = {}
    outcomes = {}
    for key, v in dict(position=[0] * len(x), **values).items():
        aps = []
        rrs = []
        hits = []
        for ids in valid:
            order = sorted(ids, key=lambda i: -v[i])
            ranks = [j for j, i in enumerate(order, 1) if y[i]["present"]]
            aps.append(sum(j / r for j, r in enumerate(ranks, 1)) / len(ranks))
            rrs.append(1 / ranks[0])
            hits.append(int(ranks[0] == 1))
        stats[key] = dict(top=sum(hits), mrr=sum(rrs) / len(valid), map=sum(aps) / len(valid))
        outcomes[key] = hits
    for key in ("selected", "adapted"):
        stats[key]["paired"] = comparison(
            outcomes[key], outcomes["evidence"], [x[ids[0]]["group"] for ids in valid]
        )
    return dict(total=len(groups), positive=len(valid), stats=stats)


def assess_regions(part, x, t, y, folder):
    doc = read(folder / (part + "_regions.json.gz"))
    check(doc["digest"] == digest(x), "region inputs")
    rr = doc["spans"]
    check(rr["original"] == [v["spans"][0] for v in t], "different starting proposals")
    good = [i for i, v in enumerate(y) if v["present"]]
    groups = [x[i].get("article", x[i]["group"]) for i in good]
    seen = [v > 0 for v in doc["margins"]]
    tables = {}
    scored = {}
    gold = [y[i] for i in good]
    for k, spans in rr.items():
        guesses = [extract(x[i], spans[i]) for i in good]
        pts = points(guesses, gold)
        scored[k] = pts
        tables[k] = dict(
            exact=sum(h for h, _ in pts),
            f1=sum(f for _, f in pts) / len(good),
            changed=sum(spans[i] != rr["original"][i] for i in good),
        )
    for k, pts in scored.items():
        tables[k]["paired"] = comparison(
            [h for h, _ in pts], [h for h, _ in scored["original"]], groups
        )
        tables[k]["f1_interval"] = continuous(pts, scored["original"], groups)
    for name in ("continued", "separate"):
        check(
            combine(rr["original"], rr[name], doc["margins"]) == rr[name + "_gate"],
            "wrong routed answer",
        )
        tables[name + "_gate"]["relative"] = comparison(
            [h for h, _ in scored[name + "_gate"]], [h for h, _ in scored[name]], groups
        )
    return dict(
        n=len(x),
        answered=len(good),
        new=sum(seen),
        new_positive=sum(seen[i] for i in good),
        stats=tables,
    )


def continuous(a, b, groups):
    keys = {v: i for i, v in enumerate(sorted(set(groups)))}
    ids = [keys[t] for t in groups]
    sizes = np.bincount(ids)
    delta = [f - g for (_, f), (_, g) in zip(a, b, strict=True)]
    ds = np.bincount(ids, weights=delta)
    rng = np.random.default_rng(22021)
    means = []
    for _ in range(40):
        ix = rng.integers(0, len(keys), (100, len(keys)))
        means.extend(ds[ix].sum(1) / sizes[ix].sum(1))
    return np.quantile(means, (0.025, 0.975)).tolist()


def reference_table(part, old, data, reference_dir, x, y, guesses, masks, region):
    sample = reference.open_sample(old / "data") if part == "test" else open_sample(data)
    settings = load(reference_dir / "settings.json")
    check(
        settings["items"] == signature(sample)
        and settings["digest"] == reference.DIGEST
        and settings["options"] == reference.OPTIONS,
        "wrong reference setting",
    )
    qwen = [
        reference.verify(q, load(reference_dir / f"{i:04d}.json")) for i, q in enumerate(sample)
    ]
    check(qwen == load(reference_dir / "qwen.json"), "recorded reference changed")
    by_key = {q["key"]: i for i, q in enumerate(x)}
    ix = [by_key[q["key"]] for q in sample]
    targets = [y[i] for i in ix]
    pos = [g["present"] for g in targets]
    stats = {"reference": summary(points(qwen, targets), pos, [a != "NO_ANSWER" for a in qwen])}
    for k in ("selected", "evidence", "useful"):
        stats[k] = summary(
            points([guesses[i] for i in ix], targets), pos, [masks["single"][k][i] for i in ix]
        )
    regions = read(region / (part + "_regions.json.gz"))["spans"]
    for k in ("original", "continued_gate", "separate_gate"):
        answers = [extract(x[i], regions[k][i]) for i in ix]
        stats[k] = summary(points(answers, targets), pos, [True] * len(ix))
    return dict(n=len(ix), present=sum(pos), truncated=qwen.count("[TRUNCATED]"), stats=stats)


def grade(old, extra, data, reader, cal, part, decisions, raw, squad, out, region=None, other=None):
    x, t, r = restore(old, extra, data, part, reader)
    d = validate(part, decisions, load(cal / "policy.json"), t, r, x)
    masks = d["masks"]
    y = labels(old, data, part, x, raw, squad)
    positive = [a["present"] for a in y]
    groups = [q.get("article", q["group"]) for q in x]
    result = dict(n=len(x), positive=sum(positive), groups=len(set(groups)))
    if part == "wiki":
        result["ranking"] = sentence_rank(x, y, d["scores"])
        print(
            "ranking",
            result["ranking"]["positive"],
            {k: v["top"] for k, v in result["ranking"]["stats"].items()},
            flush=True,
        )
        pts = [(int(v), float(v)) for v in positive]
    else:
        guesses = [extract(q, c["spans"][v["pick"]]) for q, c, v in zip(x, t, r, strict=True)]
        pts = points(guesses, y)
        result["regions"] = assess_regions(part, x, t, y, region)
        result["reference"] = reference_table(part, old, data, other, x, y, guesses, masks, region)
        if part == "reviews":
            majority = [a["yes"] * 2 > a["votes"] for a in y]
            result["majority"] = dict(
                positive=sum(majority),
                stats=matched(
                    [v if m else (0, 0.0) for v, m in zip(pts, majority, strict=True)],
                    majority,
                    masks,
                    groups,
                ),
            )
    result["all"] = summary(pts, positive, [True] * len(x))
    result["silent"] = summary(pts, positive, [False] * len(x))
    result["stats"] = matched(pts, positive, masks, groups)
    result["switched"] = sum(q["pick"] > 0 for q in r)
    result["clamped_changes"] = sum(
        a != b for a, b in zip(d["scores"]["clamped"], d["scores"]["selected"], strict=True)
    )
    for name, stats in result["stats"].items():
        print(
            name,
            {
                k: [v["right"], v["unsupported"], v["exact"]]
                for k, v in stats.items()
                if k in ("evidence", "selected", "adapted")
            },
            flush=True,
        )
    save(
        out / (part + "_judged.json.gz"),
        dict(digest=digest(x), source=signature(d), positive=positive, hits=[v[0] for v in pts]),
    )
    write(out / (part + "_stats.json"), result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in (
        "old",
        "extra",
        "data",
        "reader",
        "cal",
        "part",
        "decisions",
        "raw",
        "squad",
        "out",
    ):
        p.add_argument(name, type=str if name == "part" else Path)
    p.add_argument("--region", type=Path)
    p.add_argument("--other", type=Path)
    grade(**vars(p.parse_args()))
