"""Evaluate already fixed predictions. Paired resampling keeps repeated questions together."""

import argparse
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load, write
from role_feedback.assessment import simple, summarize, paired
from role_feedback.corpus import fingerprint, sample, subsets
from segment_memory import assessment
from segment_memory.trees import annotated, freeze
from .features import dictionary, SHUFFLES


def versus_shuffles(local, groups):
    # Three observations per question, sharing the same group id in every replicate.
    copies = np.concatenate([local["learned"]] * len(SHUFFLES))
    controls = np.concatenate([local[str(k)] for k in SHUFFLES])
    result = paired(copies, controls, groups * len(SHUFFLES))
    result["comparisons"] = len(copies)
    return result


def compare(lines, splits, scores, aggregate):
    pairs = [
        ("learned", "wide"),
        ("chosen", "original"),
        ("best_learned", "best_wide"),
        ("best_wide", "original"),
        ("best_learned", "original"),
    ]
    if "reference" in scores:
        pairs.append(("chosen", "reference"))
    report = {}
    for part, ids in splits.items():
        if not ids:
            continue
        groups = [lines[i].group for i in ids]
        local = {k: v[ids] for k, v in scores.items()}
        totals = {k: aggregate(v) for k, v in local.items()}
        report[part] = dict(
            n=len(ids),
            results=totals,
            shuffle=versus_shuffles(local, groups),
            paired={a + " vs " + b: paired(local[a], local[b], groups) for a, b in pairs},
        )
        print(part, len(ids), {k: int(v[:, 0].sum()) for k, v in local.items()}, flush=True)
    return report


def run(data, base, groups, settings, blind, out, reference=None):
    doc = read(blind / "answers.json.gz")
    selection = load(settings / "selection.json")
    lines, truth, nested = sample(data, "test", True)
    check(
        doc["inputs"] == fingerprint(lines) and doc["selection"] == signature(selection),
        "changed prediction",
    )
    splits = subsets(data, lines, nested)
    counts = dictionary(groups)["counts"]
    unknown = [i for i, q in enumerate(lines) if any(w not in counts for w in q.terms)]
    splits["unknown"] = unknown
    splits["known"] = sorted(set(splits["all"]) - set(unknown))
    rows = doc["answers"]
    trees = doc["trees"]
    check(
        rows["chosen"]
        == rows["original" if selection["chosen"] == "original" else "best_" + selection["chosen"]],
        "different choice",
    )
    if reference:
        ref = read(reference / "reference.json.gz")
        check(
            ref["inputs"]
            == (doc["inputs"] if data.is_file() else signature([(q.key, q.text) for q in lines])),
            "different reference",
        )
        rows["reference"] = ref["answers"]
        if data.is_file():
            hybrid = read(base / "joined/hybrid.json.gz")
            check(
                hybrid["inputs"] == doc["inputs"] and ref["intents"] == doc["names"],
                "reference labels",
            )
            trees["reference"] = hybrid["answers"]["chosen"]
    scores = {k: summarize(lines, a, truth, doc["names"]) for k, a in rows.items()}
    check(
        all(
            np.array_equal(scores["original"][:, 1], v[:, 1])
            for k, v in scores.items()
            if k != "reference"
        ),
        "intent drift",
    )
    result = dict(choice=selection["chosen"], flat=compare(lines, splits, scores, simple))
    check(
        result["flat"]["all"]["results"]["original"]
        == load(base / "results/results.json")["all"]["results"]["chosen"],
        "changed previous score",
    )
    if data.is_file():
        _, _, goals = annotated(data, "test")
        scores = {k: assessment.score(lines, freeze(a), goals) for k, a in trees.items()}
        result["trees"] = compare(lines, splits, scores, assessment.simple)
        check(
            result["trees"]["all"]["results"]["original"]
            == load(base / "results/limits.json")["all"]["results"]["chosen"],
            "changed previous trees",
        )
    write(out / "results.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "base", "groups", "settings", "blind", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--reference", type=Path)
    run(**vars(p.parse_args()))
