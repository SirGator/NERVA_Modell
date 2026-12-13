"""Audit conflicts by sensory equivalence class, without publishing any utterance."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from capability_lab.experiment import check, read
from corroboration.evaluate import write
from .corpus import partition, strict
from .features import features
from .folds import split


def audit(rows, y, encode):
    counts = defaultdict(Counter)
    for r in rows:
        counts[encode(r)][y[r.key]] += 1
    return dict(
        rows=len(rows),
        groups=len(counts),
        ambiguous=sum(len(c) > 1 for c in counts.values()),
        min_errors=sum(sum(c.values()) - max(c.values()) for c in counts.values()),
    )


def fast(q):
    return frozenset(features(q.text, "P"))


def run(root, folds, out):
    rows, _, y = partition(root, "train", True)
    report = {
        k: audit(rows, y, encode)
        for k, encode in [
            ("raw", lambda q: q.text),
            ("normalized", lambda q: q.group),
            ("fast", fast),
            ("joint", lambda q: (fast(q), frozenset(features(q.text, "D")))),
        ]
    }
    losses = Counter()
    for i in range(8):
        r = read(folds / f"fold-{i}.json.gz")
        old, new, test = split(rows, i)
        check(r["keys"] == [q.key for q in old + new + test], "order")
        sims = r["results"]
        before = sims["frozen-0"]["frames"][0]["probes"]
        after = sims["frozen-256"]["frames"][0]["probes"]
        last = {fast(q): q for q in new}
        for j, q in enumerate(old + new + test):
            if before[j]["choice"] == y[q.key] and after[j]["choice"] != y[q.key]:
                teacher = last[fast(q)]
                check(
                    after[j]["exact"] is not None and after[j]["choice"] == y[teacher.key],
                    "wrong recall",
                )
                category = (
                    "identical"
                    if teacher.text == q.text
                    else ("normalized" if teacher.group == q.group else "pooled")
                )
                losses[category] += 1
    check(sum(losses.values()) == 4, "inconsistent fold record")
    report["failed_recall"] = dict(losses)
    known = defaultdict(set)
    for q in rows:
        known[q.group].add(y[q.key])

    def group(q):
        return (
            "absent"
            if q.group not in known
            else ("agreement" if yt[q.key] in known[q.group] else "contradiction")
        )

    test, _, yt = partition(root, "test", True)
    report["official_vs_train"] = dict(Counter(group(q) for q in test))
    report["strict_vs_train"] = dict(Counter(group(q) for q in strict(root)))
    write(out / "ambiguity.json", report)
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "folds", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
