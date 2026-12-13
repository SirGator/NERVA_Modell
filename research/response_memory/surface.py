"""Audit repeated expressions outside copied spans, after the main measurement."""

import argparse
from collections import Counter
from pathlib import Path
import re
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import write
from .review import comparison


def counts(text, item, trace=()):
    # An occurrence inside a longer value is not extra vocabulary.
    reserved = [(a, b) for _, a, b in trace]
    tokens = Counter(v.casefold() for _, v in item["slots"])
    seen = Counter()
    for v in tokens:
        for m in re.finditer(r"(?<!\w)" + re.escape(v) + r"(?!\w)", text, re.IGNORECASE):
            if all(m.end() <= a or m.start() >= b for a, b in reserved):
                seen[v] += 1
    return tokens, seen


def summary(pairs):
    missing = more = exact = 0
    for f, text in pairs:
        wanted, actual = counts(text, f)
        missing += bool(wanted - actual)
        more += bool(actual - wanted)
        exact += bool(text.strip()) and wanted == actual
    return dict(n=len(pairs), missing=missing, extra=more, exact=exact)


def inspect(base, study, external, out):
    inputs = read(base / "test.json.gz")
    doc = read(study / "test_responses.json.gz")
    check(doc["plans"] == signature(inputs), "different plans")
    stats = {}
    for q, r in zip(inputs, doc["rows"], strict=True):
        f = q["frame"]
        if not f["slots"]:
            continue
        tab = stats.setdefault(f["source"], Counter())
        tab["n"] += 1
        a = r["outputs"][r["choice"]]
        if a["text"].strip():
            tab["present"] += 1
            _, seen = counts(a["text"], f, a["trace"])
            tab["extra"] += bool(seen)
    cases = comparison(base, study, external)
    stats["control"] = {
        k: summary([(q["frame"], answers[k]) for q, answers in cases]) for k in ("nerva", "qwen")
    }
    print(stats)
    write(out / "surface.json", stats)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "study", "external", "out"):
        p.add_argument(name, type=Path)
    inspect(**vars(p.parse_args()))
