"""Evaluate already stored answers. The test scorer cannot change the prior selection."""

import argparse
from fractions import Fraction
from pathlib import Path
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load, write
from role_feedback.assessment import paired, simple, summarize
from role_feedback.corpus import fingerprint
from .corpus import LANGUAGES, sample
from .fit import METHODS

BASES = ("original", "expanded", "other")
PAIRS = (
    ("local", "direct"),
    ("local", "uniform"),
    ("local", "locked"),
    ("direct_replay", "direct"),
    ("local_replay", "local"),
    ("local_replay", "direct_replay"),
    ("chosen", "original"),
    ("chosen", "other"),
)


def choice(scores):
    def rank(m):
        return sum(Fraction(scores[k][m]["full"], scores[k][m]["n"]) for k in LANGUAGES)

    return max(METHODS, key=rank)


def bundle(roots):
    entries = {
        k: read(p / "answers.json.gz") for k, p in zip((*BASES, *METHODS), roots, strict=True)
    }
    names = entries["original"]["names"]
    check(
        all(
            v["names"] == names and v["roles"] == entries["original"]["roles"]
            for v in entries.values()
        ),
        "changed labels",
    )
    return entries, names


def section(data, entries, names, lang, part):
    lines, truth = sample(data, lang, part, True)
    items = {k: entry["parts"][lang + "_" + part] for k, entry in entries.items()}
    fp = fingerprint(lines)
    check(all(r["inputs"] == fp for r in items.values()), "different requests")
    scores = {k: summarize(lines, doc["rows"], truth, names) for k, doc in items.items()}
    return lines, items, scores


def select(data, order, out, roots):
    entries, names = bundle(roots)
    scores = {}
    for lang in LANGUAGES:
        _, _, local = section(data, entries, names, lang, "eval")
        scores[lang] = {k: simple(s) for k, s in local.items()}
        print(lang, {k: r["full"] for k, r in scores[lang].items()})
    method = choice(scores)
    write(
        out / "policy.json",
        dict(
            order=order,
            scores=scores,
            choice=method,
            records={k: signature(doc) for k, doc in entries.items()},
        ),
    )
    print("choice", order, method)


def summarize_set(lines, ids, answers, scores):
    groups = [lines[i].group for i in ids]
    local = {k: v[ids] for k, v in scores.items()}
    results = {}
    for k, v in local.items():
        stats = simple(v)
        base = local["original"][:, 0]
        stats["lost"] = int((base * (1 - v[:, 0])).sum())
        stats["won"] = int(((1 - base) * v[:, 0]).sum())
        stats["changed"] = sum(answers[k][i] != answers["original"][i] for i in ids)
        stats["kept"] = int((base * v[:, 0]).sum())
        results[k] = stats
    return dict(
        n=len(ids),
        results=results,
        paired={a + " vs " + b: paired(local[a], local[b], groups) for a, b in PAIRS},
    )


def paired_questions(all_rows, all_scores):
    de, en = all_rows["de"], all_rows["en"]
    index = {q.key: i for i, q in enumerate(en)}
    check(all(q.key in index for q in de), "missing translations")
    indices = [index[q.key] for q in de]
    labels = [q.group for q in de]
    values = {k: v[:, 0] * all_scores["en"][k][indices, 0] for k, v in all_scores["de"].items()}
    return dict(
        n=len(de),
        both={k: int(v.sum()) for k, v in values.items()},
        paired={
            a + " vs " + b: paired(values[a][:, None], values[b][:, None], labels) for a, b in PAIRS
        },
    )


def assess(data, order, out, roots, stored, policy):
    entries, names = bundle(roots)
    info = load(policy / "policy.json")
    check(
        info["order"] == order
        and info["choice"] == choice(info["scores"])
        and info["records"] == {k: signature(v) for k, v in entries.items()},
        "selection changed",
    )
    prior = read(stored / "memory.json.gz")
    check(order == prior["language"], "swapped order")
    sources = {}
    previous = set()
    seen = set()
    for lang in LANGUAGES:
        for part in ("train", "eval"):
            lines, _ = sample(data, lang, part)
            seen.update(q.group for q in lines)
            previous.update(q.key for q in lines)
            if part == "train":
                sources[lang] = {w for q in lines for w in q.terms}
    before = sources[order]
    all_rows = {}
    all_scores = {}
    result = dict(choice=info["choice"], order=order)
    for lang in LANGUAGES:
        lines, records, scores = section(data, entries, names, lang, "test")
        check(previous.isdisjoint(q.key for q in lines), "training overlap")
        scores["chosen"] = scores[info["choice"]]
        answers = {k: d["rows"] for k, d in records.items()}
        answers["chosen"] = answers[info["choice"]]
        all_rows[lang] = lines
        all_scores[lang] = scores
        prior_groups = seen.copy()
        strict = []
        for i, q in enumerate(lines):
            if q.group not in prior_groups:
                strict.append(i)
                prior_groups.add(q.group)
        ids = list(range(len(lines)))
        known = [i for i, q in enumerate(lines) if all(w in before for w in q.terms)]
        old, grown, locked = [records[k] for k in ("original", "expanded", "locked")]
        check(old["edges"] == grown["edges"] == locked["edges"], "changed edges")
        safe = []
        for i, (base, larger) in enumerate(zip(old["keys"], grown["keys"], strict=True)):
            if base == larger:
                check(
                    base[1] < prior["intent"]["inputs"]
                    and base[3] < prior["role"]["inputs"]
                    and base == locked["keys"][i],
                    "unexpected suffix",
                )
                check(
                    old["rows"][i] == grown["rows"][i] == locked["rows"][i],
                    "unchanged support violated",
                )
                safe.append(i)
        splits = dict(
            all=ids,
            strict=strict,
            known=known,
            unknown=sorted(set(ids) - set(known)),
            safe=safe,
            changed_inputs=sorted(set(ids) - set(safe)),
        )
        result[lang] = {k: summarize_set(lines, s, answers, scores) for k, s in splits.items() if s}
        print(
            lang,
            {k: v["full"] for k, v in result[lang]["all"]["results"].items()},
            len(safe),
            flush=True,
        )
    result["paired"] = paired_questions(all_rows, all_scores)
    write(out / "results.json", result)
    print("both", result["paired"]["both"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn in (select, assess):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        cmd.add_argument("data", type=Path)
        cmd.add_argument("order", choices=LANGUAGES)
        cmd.add_argument("out", type=Path)
        if fn == assess:
            cmd.add_argument("stored", type=Path)
            cmd.add_argument("policy", type=Path)
        cmd.add_argument("roots", nargs=len(BASES) + len(METHODS), type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
