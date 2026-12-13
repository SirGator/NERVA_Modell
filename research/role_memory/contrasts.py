"""Exploratory paired differences in full accuracy and micro-F1 over identical text groups."""

import argparse
from pathlib import Path
import numpy as np
from allocation.corpus import strict
from capability_lab.experiment import read, signature, check
from corroboration.evaluate import write
from .corpus import block
from .assessment import evaluate, paired


def span_counts(gold, guesses, groups):
    index = {k: i for i, k in enumerate(sorted(set(groups)))}
    counts = np.zeros((len(index), 2), dtype=np.int64)
    for targets, (_, answers), key in zip(gold, guesses, groups, strict=True):
        hits = len(set(targets).intersection(map(tuple, answers)))
        counts[index[key]] += (2 * hits, len(targets) + len(answers))
    return counts


def f1_delta(a, b):
    check(a.shape == b.shape and len(a) > 0, "unequal groups")

    def score(data):
        num, den = data.T
        return num / np.maximum(1, den)

    rng = np.random.default_rng(14001)
    draws = []
    for _ in range(40):
        ids = rng.integers(0, len(a), (100, len(a)))
        draws.extend(score(a[ids].sum(1)) - score(b[ids].sum(1)))
    return dict(
        mean=float(score(a.sum(0)) - score(b.sum(0))),
        interval=np.quantile(draws, (0.025, 0.975)).tolist(),
    )


def run(data, mixed, out, reference=None):
    lines, _, gold = block(data, "test", True)
    ids = {q.key for q in strict(data)}
    signature_test = signature([(q.key, q.text) for q in lines])
    paths = [(mixed / "transfer.json.gz", ["mixed", "cal_joint", "cal_sequence"])]
    if reference:
        paths.append((reference / "reference.json.gz", None))
    answers = {}
    for path, names in paths:
        doc = read(path)
        check(doc["inputs"] == signature_test, "different questions")
        if names is None:
            answers["reference"] = doc["answers"]
        else:
            answers.update({k: doc["answers"][k] for k in names})
    report = {}
    for part in ("all", "strict"):
        indexes = [i for i, q in enumerate(lines) if part == "all" or q.key in ids]
        subset = [lines[i] for i in indexes]
        groups = [q.group for q in subset]
        targets = [gold[q.key][1] for q in subset]
        flags, counts = {}, {}
        for k, rows in answers.items():
            check(len(rows) == len(lines), "incomplete answers")
            guesses = [rows[i] for i in indexes]
            _, flags[k] = evaluate(subset, gold, guesses, set(), set())
            counts[k] = span_counts(targets, guesses, groups)
        report[part] = {
            k: dict(
                full=paired(flags["mixed"], flags[k], groups),
                f1=f1_delta(counts["mixed"], counts[k]),
            )
            for k in answers
            if k != "mixed"
        }
        print(part, report[part])
    write(out / "contrasts.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "mixed", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--reference", type=Path)
    run(**vars(p.parse_args()))
