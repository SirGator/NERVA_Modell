"""Evaluate the temporary word assignments separately from the trained dictionary."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load, write
from role_feedback.assessment import simple, summarize, paired
from role_feedback.corpus import fingerprint, sample, subsets
from segment_memory import assessment
from segment_memory.trees import annotated, freeze
from .features import dictionary


def compare(lines, splits, scores, aggregate):
    pairs = [("new", "fixed"), ("new", "shift"), ("chosen", "fixed")]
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
            paired={a + " vs " + b: paired(local[a], local[b], groups) for a, b in pairs},
        )
        print(part, len(ids), {k: int(v[:, 0].sum()) for k, v in local.items()})
    return report


def run(data, groups, policy, blind, out):
    doc = read(blind / "temporary.json.gz")
    conf = load(policy / "temporary.json")
    lines, truth, nested = sample(data, "test", True)
    check(
        doc["inputs"] == fingerprint(lines) and doc["selection"] == signature(conf), "changed data"
    )
    splits = subsets(data, lines, nested)
    counts = dictionary(groups)["counts"]
    unknown = [i for i, q in enumerate(lines) if any(w not in counts for w in q.terms)]
    splits["unknown"] = unknown
    splits["known"] = sorted(set(splits["all"]) - set(unknown))
    answers = doc["answers"]
    check(all(answers["new"][i] == answers["fixed"][i] for i in splits["known"]), "known drift")
    values = {k: summarize(lines, a, truth, doc["names"]) for k, a in answers.items()}
    report = dict(
        choice=conf["chosen"],
        flat=compare(lines, splits, values, simple),
        affected=sum(bool(v) for v in doc["changes"]["new"]),
    )
    if data.is_file():
        _, _, goals = annotated(data, "test")
        scores = {k: assessment.score(lines, freeze(a), goals) for k, a in doc["trees"].items()}
        report["trees"] = compare(lines, splits, scores, assessment.simple)
    write(out / "results.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "groups", "policy", "blind", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
