"""Post-hoc MTOP analysis. Includes an explicitly labelled outer annotation intervention."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, signature, save
from corroboration.evaluate import read as load, write
from role_feedback.assessment import paired
from role_feedback.corpus import fingerprint, subsets
from .assessment import score, simple
from .bind import setup
from .expand import lookup
from .joining import gaps, apply
from .trees import annotated, shape, depth, freeze


def children(t):
    return [child for _, _, child in t[1] if child]


def subtrees(t):
    yield t
    for child in children(t):
        yield from subtrees(child)


def rule(t):
    return t[0], tuple(sorted((r, child[0] if child else "") for r, _, child in t[1]))


def strata(lines, targets, train, splits):
    rules = {rule(t) for root in train for t in subtrees(root)}
    names = {shape(t) for t in train}
    earlier = {t for root in train for child in children(root) for t in subtrees(child)}
    new = set(splits["strict"])
    parts = dict(
        all=splits["all"],
        nested=splits["nested"],
        deep=[],
        new_child=[],
        strict_new_child=[],
        recombined=[],
        new_rule=[],
        seen_form=[],
    )
    for i in splits["nested"]:
        t = targets[lines[i].key]
        if depth(t) > 2:
            parts["deep"].append(i)
        if any(c not in earlier for c in children(t)):
            parts["new_child"].append(i)
            if i in new:
                parts["strict_new_child"].append(i)
        if shape(t) in names:
            parts["seen_form"].append(i)
        elif all(rule(x) in rules for x in subtrees(t)):
            parts["recombined"].append(i)
        else:
            parts["new_rule"].append(i)
    return parts


def run(binary, data, study, out):
    base = study / "inner"
    inputs, reader, cut = setup(
        binary, study / "development", base, study / "policy", study / "links"
    )
    choice = load(study / "decision/bindings.json")
    original = read(study / "blind/answers.json.gz")
    joined = read(study / "joined/bound.json.gz")
    lines, labels, truth = annotated(data, "test")
    fp = fingerprint(lines)
    check(
        fp == original["inputs"] == joined["inputs"]
        and inputs == choice["inputs"]
        and joined["config"] == signature(choice)
        and original["selection"] == signature(load(study / "development/selection.json")),
        "different study",
    )
    use = choice["chosen"]

    def states_for(rows, names):
        values = gaps(binary, study / "links", lines, rows, names, use["method"])
        return apply(lines, rows, names, values, use["cutoff"])

    states, layout = states_for(original["rows"]["chosen"], original["names"])
    check(layout == joined["layout"], "different grouping")
    methods = {"memory": lookup(base, states)}
    maximum = reader.levels
    for k in range(maximum + 1):
        reader.levels = k
        methods[f"depth{k + 1}"] = reader.decode(states, cut)
    deployed = f"depth{maximum + 1}"
    check(tuple(methods[deployed]) == freeze(joined["answers"]["chosen"]), "different tree")

    # Only here are test labels supplied to a reader. No thresholds or models change.
    names = original["names"] + sorted({v for v, _ in labels.values()} - set(original["names"]))
    given = [(names.index(labels[q.key][0]), labels[q.key][1]) for q in lines]
    paired_rows = list(zip(original["rows"]["chosen"], given, strict=True))
    for mode, supplied in (
        ("provided_intent", [(i, s) for (_, s), (i, _) in paired_rows]),
        ("provided_spans", [(i, s) for (i, _), (_, s) in paired_rows]),
        ("provided_outer", given),
    ):
        aid, _ = states_for(supplied, names)
        methods[mode] = reader.decode(aid, cut)
    save(out / "intervention.json.gz", dict(inputs=fp, methods=methods))

    _, _, train = annotated(data, "train")
    splits = subsets(data, lines, {k for k, t in truth.items() if children(t)})
    parts = strata(lines, truth, list(train.values()), splits)
    scores = {k: score(lines, v, truth) for k, v in methods.items()}
    check(not scores["memory"][parts["new_child"], 0].any(), "unseen stored subtree")
    comparisons = [(deployed, "memory"), (deployed, "depth2")]
    comparisons += [(name, deployed) for name in methods if name.startswith("provided_")]
    report = {}
    for part, ids in parts.items():
        local = {k: v[ids] for k, v in scores.items()}
        group = [lines[i].group for i in ids]
        report[part] = dict(
            n=len(ids),
            results={k: simple(v) for k, v in local.items()},
            paired={
                a + " vs " + b: paired(local[a], local[b], group) for a, b in comparisons if ids
            },
        )
        print(part, len(ids), {k: int(v[:, 0].sum()) for k, v in local.items()})
    write(out / "diagnosis.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "study", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
