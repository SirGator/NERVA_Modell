"""Evaluate saved decisions only, resampling connected components together."""

from collections import Counter
import json
import numpy as np
from capability_lab.experiment import check, dump
from .pairs import pairs, groups, fold, gold


def write(path, doc):
    with path.open("xb") as f:
        f.write(dump(doc))


def read(path):
    return json.loads(path.read_bytes())


def summarize(root, predictions, contrasts, confidence=None):
    rows = pairs(root)
    keys = [p.key for p in rows]
    labels = gold(root)
    return matched(keys, labels, groups(rows), predictions, contrasts, confidence)


def matched(keys, labels, group, predictions, contrasts, confidence=None):
    check(
        set(labels) == set(keys) and all(set(keys) == set(r) for r in predictions.values()),
        "missing predictions",
    )
    names = sorted(set(group.values()))
    bucket = {k: i for i, k in enumerate(names)}
    index = np.asarray([bucket[group[k]] for k in keys])
    folds = np.asarray([fold(group[k]) for k in keys])
    counts = np.bincount(index)
    y = np.asarray([labels[k] for k in keys])
    hits = {}
    metrics = {}
    for name, p in predictions.items():
        answers = np.asarray([p[k] for k in keys])
        check(bool(np.isin(answers, [-1, 0, 1]).all()), "not a decision")
        h = hits[name] = (answers == y).astype(int)
        m = dict(
            correct=int(h.sum()),
            miss=int(np.sum(answers < 0)),
            no=int(np.sum(answers == 0)),
            yes=int(np.sum(answers == 1)),
            accuracy=float(h.mean()),
            balanced=float((h[y == 0].mean() + h[y == 1].mean()) / 2),
            by_class=[int(h[y == j].sum()) for j in [0, 1]],
            by_fold=[int(h[folds == j].sum()) for j in range(5)],
        )
        if confidence and name in confidence:
            v = confidence[name]
            order = sorted(range(len(keys)), key=lambda i: (-v[keys[i]], keys[i]))
            m["answered"] = {str(n): int(h[order[:n]].sum()) for n in (200, 400, 600, 800)}
        metrics[name] = m
    idx = np.random.default_rng(12416).integers(0, len(names), (4000, len(names)))
    n = counts[idx].sum(1)
    report = {}
    for new, base in contrasts:
        d = hits[new] - hits[base]
        totals = np.bincount(index, weights=d)
        report[f"{new}-{base}"] = dict(
            mean=float(d.mean()),
            interval=np.quantile(totals[idx].sum(1) / n, [0.025, 0.975]).tolist(),
            gain=int((d > 0).sum()),
            loss=int((d < 0).sum()),
        )
    return dict(
        n=len(keys),
        components=len(names),
        folds=list(map(int, np.bincount(folds))),
        class_counts=dict(Counter(map(int, y))),
        metrics=metrics,
        paired=report,
    )
