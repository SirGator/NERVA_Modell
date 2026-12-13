"""Join sealed predictions to the test labels and pair whole utterance groups."""

import argparse
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, signature
from corroboration.evaluate import read, write
from .corpus import partition, sample, strict, examples
from .reference import MODES, decode


def paired(a, b, groups):
    names = sorted(set(groups))
    lookup = {g: i for i, g in enumerate(names)}
    index = np.asarray([lookup[g] for g in groups])
    d = a.astype(int) - b.astype(int)
    totals = np.bincount(index, weights=d)
    sizes = np.bincount(index)
    rng = np.random.default_rng(12812)
    means = []
    for _ in range(40):
        i = rng.integers(0, len(names), (100, len(names)))
        means.extend(totals[i].sum(axis=1) / sizes[i].sum(axis=1))
    return dict(
        mean=float(d.mean()),
        gain=int((d > 0).sum()),
        loss=int((d < 0).sum()),
        interval=np.quantile(means, [0.025, 0.975]).tolist(),
    )


def evaluate(keys, y, groups, outputs, compare):
    truth = np.array([y[k] for k in keys])
    unique, totals = np.unique(truth, return_counts=True)
    records, ok = {}, {}
    for name, p in outputs.items():
        guess = np.array([-1 if p[k] is None else p[k] for k in keys])
        check(bool(((guess >= -1) & (guess < 60)).all()), "not a decision")
        ok[name] = truth == guess
        per = [int(ok[name][truth == i].sum()) for i in unique]
        records[name] = dict(
            correct=int(ok[name].sum()),
            accuracy=float(ok[name].mean()),
            empty=int((guess == -1).sum()),
            macro=float(np.mean(per / totals)),
            by_class=per,
        )
    differences = {k + "-" + h: paired(ok[k], ok[h], [groups[j] for j in keys]) for k, h in compare}
    return dict(
        n=len(keys),
        groups=len({groups[k] for k in keys}),
        classes=unique.tolist(),
        counts=totals.tolist(),
        metrics=records,
        paired=differences,
    )


def run(root, blind, qwen, out):
    inputs, lookup, _ = partition(root, "test")
    groups = {q.key: q.group for q in inputs}
    saved = read(blind / "predictions.json")
    chosen = sample(root)
    check(
        saved["inputs"] == signature([(q.key, q.text) for q in inputs])
        and saved["official"] == list(groups)
        and saved["strict"] == [q.key for q in strict(root)]
        and saved["sample"] == [q.key for q in chosen],
        "mismatched queries",
    )
    names, items = examples(root)
    check(names == lookup, "different labels")
    reference = {}
    if qwen is not None:
        for mode in MODES:
            reference[mode] = {
                q.key: decode(names, items, mode, q, read(qwen / mode / f"{i:04d}.json"))
                for i, q in enumerate(chosen)
            }
        write(out / "qwen.json", reference)
    _, _, truth = partition(root, "test", True)
    results = {}
    for split in ("official", "strict", "sample"):
        outputs = dict(saved["predictions"])
        contrasts = [("best", k) for k in ("bayes_words", "words", "bayes_best")]
        if split == "sample" and reference:
            outputs.update(reference)
            contrasts.extend([("best", "labels"), ("best", "examples"), ("examples", "labels")])
        r = evaluate(saved[split], truth, groups, outputs, contrasts)
        results[split] = r
        print(split, r["n"], {k: t["correct"] for k, t in r["metrics"].items()})
    write(out / "report.json", results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("blind", type=Path)
    p.add_argument("qwen", type=Path, nargs="?", help="optional frozen local reference directory")
    p.add_argument("out", type=Path)
    run(**vars(p.parse_args()))
