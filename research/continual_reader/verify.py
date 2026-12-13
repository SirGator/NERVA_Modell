"""Encode exact responses for a separate count in Lean, retaining no words or labels."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, signature
from corroboration.evaluate import read as load
from role_feedback.corpus import fingerprint
from .assessment import BASES, bundle
from .corpus import LANGUAGES, sample
from .fit import METHODS


def classes(answers):
    """Per line these are equality classes, not scores."""
    ids = {}
    values = []
    for intent, marks in answers:
        key = (intent, tuple(map(tuple, marks)))
        values.append(ids.setdefault(key, len(ids)))
    return values


def run(data, policy, out, roots):
    entries, names = bundle(roots)
    results = load(policy / "results.json")
    schema = load(policy / "policy.json")
    check(
        schema["records"] == {k: signature(v) for k, v in entries.items()}, "stored answers changed"
    )
    methods = (*BASES, *METHODS)
    rows = []
    rank = {}
    for language_id, lang in enumerate(LANGUAGES):
        lines, truth = sample(data, lang, "test", True)
        parts = {k: doc["parts"][lang + "_test"] for k, doc in entries.items()}
        fp = fingerprint(lines)
        check(all(src["inputs"] == fp for src in parts.values()), "order mismatch")
        if language_id == 1:
            check(set(rank) <= {q.key for q in lines}, "unmatched question")
        old, larger = parts["original"], parts["expanded"]
        check(old["edges"] == larger["edges"] == parts["locked"]["edges"], "changed transitions")
        for j, q in enumerate(lines):
            label, marks = truth[q.key]
            codes = classes([(names.index(label), marks)] + [parts[k]["rows"][j] for k in methods])
            n = rank.setdefault(q.key, len(rank))
            protected = old["keys"][j] == larger["keys"][j]
            rows.append([language_id, n, int(protected), *codes])
    with (out / "observations.txt").open("x") as f:
        for record in rows:
            print(*record, file=f)
    with (out / "reference.csv").open("x") as f:
        for j, k in enumerate(methods, 1):
            for language_id, lang in enumerate(LANGUAGES):
                full = results[lang]["all"]["results"][k]
                guarded = results[lang].get("safe")
                print(
                    language_id,
                    j,
                    full["n"],
                    full["full"],
                    full["lost"],
                    full["won"],
                    full["changed"],
                    guarded["n"] if guarded else 0,
                    guarded["results"][k]["changed"] if guarded else 0,
                    sep=",",
                    file=f,
                )
            print(2, j, results["paired"]["n"], results["paired"]["both"][k], sep=",", file=f)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "policy", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("roots", nargs=len(BASES) + len(METHODS), type=Path)
    run(**vars(p.parse_args()))
