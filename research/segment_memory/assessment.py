"""Assess canonical trees and explicitly count the limits imposed by copying values."""

import argparse
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load, write
from role_feedback.assessment import paired
from role_feedback.corpus import fingerprint, subsets
from .trees import annotated, freeze, shape, depth, copyable


def score(lines, trees, truth):
    result = []
    for q, t in zip(lines, trees, strict=True):
        expected = truth[q.key]
        active = depth(t) > 1
        needed = depth(expected) > 1
        result.append(
            (
                t == expected,
                shape(t) == shape(expected),
                active,
                active and needed,
                needed,
                copyable(q.terms, t),
            )
        )
    return np.array(result, dtype=np.int64)


def simple(rows):
    exact, form, proposed, hit, required, possible = rows.sum(axis=0).tolist()
    return dict(
        n=len(rows),
        exact=exact,
        shape=form,
        proposed=proposed,
        detections=hit,
        required=required,
        f1=2 * hit / max(1, proposed + required),
        verbatim=possible,
    )


def assess(data, policy, sealed, out, reference=None):
    conf = load(policy / "tree_choice.json")
    doc = read(sealed / "trees.json.gz")
    check(doc["selection"] == signature(conf), "changed choice")
    outputs = doc["outputs"]
    check(outputs["chosen"] == outputs[conf["chosen"]["method"]], "inconsistent publication")
    contrasts = [("full", k) for k in ("plain", "lookup", "context")] + [("chosen", "original")]
    if reference:
        other = read(reference / "external.json.gz")
        check(
            doc["inputs"] == other["inputs"] and doc["selection"] == other["selection"],
            "different comparison",
        )
        outputs.update(other["outputs"])
        contrasts += [("full", "hybrid"), ("hybrid", "external")]
    lines, _, truth = annotated(data, "test")
    check(doc["inputs"] == fingerprint(lines), "different queries")
    _, _, train = annotated(data, "train")
    known = {shape(t) for t in train.values()}
    seen = set(train.values())
    nested = {q.key for q in lines if depth(truth[q.key]) > 1}
    splits = subsets(data, lines, nested)
    splits["novel_shape"] = [i for i, q in enumerate(lines) if shape(truth[q.key]) not in known]
    splits["novel_nested_shape"] = sorted(
        set(splits["novel_shape"]) & set(splits.get("nested", []))
    )
    splits["novel_nested_tree"] = [
        i for i, q in enumerate(lines) if q.key in nested and truth[q.key] not in seen
    ]
    splits["deep"] = [i for i, q in enumerate(lines) if depth(truth[q.key]) > 2]
    allowed = np.array([copyable(q.terms, truth[q.key]) for q in lines])
    scores = {k: score(lines, freeze(trees), truth) for k, trees in outputs.items()}
    for k in ("plain", "original", "context", "full"):
        check(
            scores[k][:, 5].all() and not scores[k][~allowed, 0].any(), "impossible copied values"
        )
    report = dict(method=conf["chosen"]["method"])
    for part, ids in splits.items():
        if not ids:
            continue
        rows = {k: v[ids] for k, v in scores.items()}
        group = [lines[i].group for i in ids]
        report[part] = dict(
            n=len(ids),
            verbatim_limit=int(allowed[ids].sum()),
            results={k: simple(v) for k, v in rows.items()},
            paired={a + " vs " + b: paired(rows[a], rows[b], group) for a, b in contrasts},
        )
        print(
            part,
            len(ids),
            report[part]["verbatim_limit"],
            {k: v["exact"] for k, v in report[part]["results"].items()},
        )
    write(out / "trees.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "policy", "sealed", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--reference", type=Path)
    assess(**vars(p.parse_args()))
