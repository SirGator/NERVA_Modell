"""Minimum number of ordered copy fragments for a leaf, ignoring the learned decoder."""

import argparse
from collections import Counter
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load, write
from role_feedback.corpus import fingerprint, subsets
from role_feedback.assessment import paired
from .trees import annotated, freeze, leaves, depth, shape, copyable
from .assessment import score, simple


def pieces(terms, goal):
    """Minimum fragments ending at each source index. None means impossible."""
    if not goal:
        return 0
    prev = {i: 1 for i, x in enumerate(terms) if x == goal[0]}
    for token in goal[1:]:
        curr = {}
        for i, x in enumerate(terms):
            if x != token:
                continue
            costs = [cost + int(j + 1 < i) for j, cost in prev.items() if j < i]
            if costs:
                curr[i] = min(costs)
        prev = curr
    return min(prev.values(), default=None)


def burden(terms, tree):
    costs = [pieces(terms, v) for v in leaves(tree)]
    return -1 if None in costs else max(costs, default=0)


def assess(data, decision, sealed, initial, out, reference=None):
    config = load(decision / "bindings.json")
    doc = read(sealed / "bound.json.gz")
    old = read(initial / "trees.json.gz")
    check(
        doc["config"] == signature(config) and doc["inputs"] == old["inputs"], "incompatible data"
    )
    rows = doc["answers"]
    check(
        rows["separate"] == old["outputs"]["chosen"]
        and rows["chosen"] == rows[config["chosen"]["method"]],
        "application mismatch",
    )
    comparisons = [
        ("lexical", "separate"),
        ("lexical", "role"),
        ("chosen", "separate"),
        ("chosen", "always"),
    ]
    if reference:
        ext = read(reference / "hybrid.json.gz")
        check(
            ext["config"] == doc["config"] and ext["inputs"] == doc["inputs"],
            "different comparison",
        )
        rows["hybrid"] = ext["answers"]["chosen"]
        comparisons.append(("chosen", "hybrid"))
    lines, _, truth = annotated(data, "test")
    check(doc["inputs"] == fingerprint(lines), "changed data")
    _, _, train = annotated(data, "train")
    forms = {shape(t) for t in train.values()}
    copies = np.array([burden(q.terms, truth[q.key]) for q in lines])
    check(
        all(
            (0 <= n <= 1) == copyable(q.terms, truth[q.key])
            for n, q in zip(copies, lines, strict=True)
        ),
        "contiguous bound",
    )
    nested = {q.key for q in lines if depth(truth[q.key]) > 1}
    splits = subsets(data, lines, nested)
    splits["gaps"] = np.nonzero(copies > 1)[0].tolist()
    splits["blocked"] = np.nonzero(copies < 0)[0].tolist()
    splits["contiguous"] = np.nonzero((copies >= 0) & (copies <= 1))[0].tolist()
    splits["novel_nested_shape"] = [
        i for i in splits.get("nested", []) if shape(truth[lines[i].key]) not in forms
    ]
    splits["deep"] = [i for i, q in enumerate(lines) if depth(truth[q.key]) > 2]
    totals = {k: score(lines, freeze(v), truth) for k, v in rows.items()}
    for key, guesses in rows.items():
        check(
            all(burden(q.terms, t) >= 0 for q, t in zip(lines, guesses, strict=True))
            and not totals[key][copies < 0, 0].any(),
            "impossible ordered copy",
        )
    report = dict(
        method=config["chosen"]["method"],
        joins=doc["joins"],
        burdens=dict(Counter(map(int, copies))),
        ordered_limit=int(sum(copies >= 0)),
    )
    for part, ids in splits.items():
        if not ids:
            continue
        local = {k: v[ids] for k, v in totals.items()}
        group = [lines[i].group for i in ids]
        report[part] = dict(
            n=len(ids),
            results={k: simple(v) for k, v in local.items()},
            paired={a + " vs " + b: paired(local[a], local[b], group) for a, b in comparisons},
        )
        print(part, len(ids), {k: v["exact"] for k, v in report[part]["results"].items()})
    write(out / "limits.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "decision", "sealed", "initial", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--reference", type=Path)
    assess(**vars(p.parse_args()))
