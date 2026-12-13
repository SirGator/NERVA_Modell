"""Evaluate the fixed choices. This is the first step to read SQuAD evaluation labels."""

import argparse
from collections import Counter
from pathlib import Path
from capability_lab.experiment import read, check, signature
from corroboration.evaluate import write, read as load
from event_memory.pairs import labels, pairs
from event_memory.assessment import metrics, compare
from event_memory.trial import triples
from .course import sets, digest, correct
from .passages import answers, normalized, extract


def load_choices(root, tips, policy, part):
    doc = load(policy / "policy.json")
    source = doc["models"]["source"]
    x, t, _ = sets(source, root, tips, part)
    picks = read(policy / (part + "_choices.json.gz"))
    check(
        picks["digest"] == digest(x)
        and picks["tips"] == signature(t)
        and picks["policy"] == signature(doc),
        "changed choice",
    )
    for mode, indices in picks["choices"].items():
        floor = -1 if mode in {"evidence", "gap", "silent"} else 0
        check(
            all(floor <= i < len(c["spans"]) for i, c in zip(indices, t, strict=True)),
            "illegal candidate",
        )
    return x, t, picks["choices"]


def changes(first, new, indices, targets):
    out = Counter()
    for a, b, i, t in zip(first, new, indices, targets, strict=True):
        if i != 0:
            out["switched"] += 1
            if a and not b:
                out["lost"] += 1
            elif not a and b:
                out["won"] += 1
            elif a:
                out["both_right"] += 1
            else:
                out["both_wrong"] += 1
                out["missing"] += not t
    check(sum(new) - sum(first) == out["won"] - out["lost"], "bad accounting")
    return {k: out[k] for k in ("switched", "lost", "won", "both_right", "both_wrong", "missing")}


def review_sentences(root, tips, policy, part, out):
    x, t, choices = load_choices(root, tips, policy, part)
    source = load(policy / "policy.json")["models"]["source"]
    y = labels(root, part, "targets")
    grouped = {}
    if source == "bank":
        pos = labels(root, part, "locations")
        grouped = dict(pair=list(pairs(x, pos, y)), triple=list(triples(x, pos, y)))
    targets = [correct(source, q, r, a) for q, r, a in zip(x, t, y, strict=True)]
    first = [0 in g for g in targets]
    new_ids = [i for i, v in enumerate(t) if not v["known"]]
    result = {"covered": sum(bool(v) for v in targets), "stats": {}}
    for mode, idx in choices.items():
        pred = [c["spans"][i] for i, c in zip(idx, t, strict=True)]
        hits = [a == b for a, b in zip(pred, y, strict=True)]
        stat = metrics(pred, y, range(len(x)))
        stat["novel"] = metrics(pred, y, new_ids)
        stat["changes"] = changes(first, hits, idx, targets)
        for k, groups in grouped.items():
            stat[k] = dict(hit=sum(all(hits[i] for i in g) for g in groups), n=len(groups))
        if mode == "selected":
            stat["paired"] = compare(hits, first, x)
        result["stats"][mode] = stat
        print(part, mode, stat["hit"], round(stat["token_f1"], 5), stat["changes"], flush=True)
    write(out / (part + ".json"), result)


def text_score(text, y):
    # Standard SQuAD normalization. A missing prediction is an explicit refusal.
    pred = normalized(text or "")
    best_exact = 0
    best_f1 = 0.0
    for ref in [normalized(a["text"]) for a in y["answers"]] or [""]:
        exact = int(pred == ref)
        a = pred.split()
        b = ref.split()
        common = sum((Counter(a) & Counter(b)).values())
        f1 = 2 * common / (len(a) + len(b)) if a and b else float(exact)
        best_exact = max(best_exact, exact)
        best_f1 = max(best_f1, f1)
    return best_exact, best_f1


def summarize(guesses, y):
    points = [text_score(text, a) for text, a in zip(guesses, y, strict=True)]
    all_ids = list(range(len(y)))
    yes = [j for j in all_ids if y[j]["present"]]
    no = [j for j in all_ids if not y[j]["present"]]

    def summary(ids):
        return dict(
            n=len(ids),
            answered=sum(guesses[i] is not None for i in ids),
            exact=sum(points[i][0] for i in ids),
            f1=sum(points[i][1] for i in ids) / max(1, len(ids)),
        )

    return dict(
        total=summary(all_ids),
        answerable=summary(yes),
        unanswerable=summary(no),
        blank_normalized=sum(p is not None and not normalized(p) for p in guesses),
    )


def materialize(x, t, idx):
    return [
        extract(q, c["spans"][i]) if i >= 0 else None for q, c, i in zip(x, t, idx, strict=True)
    ]


def review_passages(root, tips, policy, raw, out):
    x, t, choices = load_choices(root, tips, policy, "test")
    y = answers(root, "test", x, raw)
    ids = [i for i, r in enumerate(y) if r["present"]]
    targets = [correct("paragraph", x[i], t[i], y[i]) for i in ids]
    first = [0 in g for g in targets]
    result = dict(covered=sum(bool(v) for v in targets), stats={})
    by_article = [dict(group=x[i]["article"]) for i in ids]
    for mode, idx in choices.items():
        texts = materialize(x, t, idx)
        stat = summarize(texts, y)
        if mode not in ("gap", "evidence", "silent"):
            hits = [idx[i] in g for i, g in zip(ids, targets, strict=True)]
            stat["changes"] = changes(first, hits, [idx[i] for i in ids], targets)
            if mode == "selected":
                stat["paired"] = compare(hits, first, by_article)
        if mode in ("selected", "first", "evidence"):
            write(
                out / (mode + "_answers.json"),
                {q["key"]: p or "" for q, p in zip(x, texts, strict=True)},
            )
        print(mode, stat["total"], stat["answerable"], stat["unanswerable"], flush=True)
        result["stats"][mode] = stat
    write(out / "passage.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (review_sentences, "root tips policy part out"),
        (review_passages, "root tips policy raw out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=str if k == "part" else Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
