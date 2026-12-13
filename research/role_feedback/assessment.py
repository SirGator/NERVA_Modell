"""Evaluate already sealed proposals. No choice of parameters on these outcomes."""

import argparse
from collections import Counter
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import write, read as load
from .corpus import fingerprint, sample, subsets
from .selection import matches


def summarize(rows, answers, truth, names):
    results = []
    for q, (i, spans) in zip(rows, answers, strict=True):
        expected, z = truth[q.key]
        check(i is None or 0 <= i < len(names), "intent")
        current = list(map(tuple, spans))
        end = 0
        for a, b, r in current:
            check(end <= a < b <= len(q.terms) and isinstance(r, str), "bad output")
            end = b
        right = i is not None and names[i] == expected
        full = matches(q, (i, spans), truth, names)
        results.append(
            (
                int(full),
                int(right),
                int(current == z),
                2 * len(set(z).intersection(current)),
                len(z) + len(current),
            )
        )
    return np.array(results, dtype=np.int64)


def simple(rows):
    full, intent, roles, num, den = rows.sum(axis=0).tolist()
    return dict(n=len(rows), full=full, intent=intent, roles=roles, f1=num / max(1, den))


def paired(a, b, groups):
    keys = {k: i for i, k in enumerate(sorted(set(groups)))}
    ids = [keys[k] for k in groups]
    sizes = np.bincount(ids)
    delta = a[:, 0] - b[:, 0]
    diffs = np.bincount(ids, weights=delta)
    rng = np.random.default_rng(15001)
    means = []
    for _ in range(40):
        ids = rng.integers(0, len(keys), (100, len(keys)))
        means.extend(diffs[ids].sum(1) / sizes[ids].sum(1))
    won = int((delta > 0).sum())
    lost = int((delta < 0).sum())
    check(won - lost == int(delta.sum()), "incorrect change accounting")
    return dict(
        groups=len(keys),
        won=won,
        lost=lost,
        delta=float(delta.mean()),
        interval=np.quantile(means, (0.025, 0.975)).tolist(),
    )


def bound(early, late, first, second):
    # First and second have disjoint intent hypotheses whenever a switch is allowed.
    check(not (first & second).any(), "overlapping offers")
    results = {}
    for g in range(33):
        score = g * late - 8 * early
        guard = max(0, int(score[first].max(initial=0)))
        results[str(g)] = dict(
            guard=guard,
            reachable=int((second & (score > guard)).sum()),
            separated=bool((score[second] > guard).all()),
        )
    best = max(results, key=lambda k: results[k]["reachable"])
    return dict(
        total=int(first.sum() + second.sum()),
        available=int(second.sum()),
        gains=results,
        best=int(best),
        reachable=results[best]["reachable"],
    )


def transitions(voltages, doc):
    before = doc["bits"]["typed"]
    after = doc["bits"]["other_matched"]
    states = ["both_first", "two_fixed", "cycle", "both_second"]
    return [
        states[2 * int(a) + int(b)] if first[0] is not None else "abstain"
        for a, b, first in zip(before, after, voltages["first"], strict=True)
    ]


def run(data, models, blind, reference, out, previous=None):
    info = load(models / "readers.json")
    doc = read(blind / "answers.json.gz")
    bundle = read(blind / "voltages.json.gz")
    ref = read(reference / "reference.json.gz")
    check(doc["models"] == bundle["models"] == signature(info), "model mismatch")
    lines, truth, nested = sample(data, "test", True)
    check(doc["inputs"] == bundle["inputs"] == fingerprint(lines), "input mismatch")
    branches = doc["answers"]
    check(branches["silent"] == bundle["first"], "silent path")
    if info["corpus"] == "massive":
        check(
            previous and read(previous / "transfer.json.gz")["answers"]["mixed"] == bundle["first"],
            "previous baseline changed",
        )
        check(ref["inputs"] == signature([(q.key, q.text) for q in lines]), "different comparison")
    else:
        check(
            ref["inputs"] == doc["inputs"] and ref["intents"] == info["intents"], "reference labels"
        )
    results = {name: summarize(lines, a, truth, info["intents"]) for name, a in branches.items()}
    results["reference"] = summarize(lines, ref["answers"], truth, info["intents"])
    other = summarize(lines, bundle["second"], truth, info["intents"])
    states = transitions(bundle, doc)
    report = dict(deployed=doc["deployed"], settings=doc["settings"])
    raw = np.array(bundle["gap"], dtype=np.int64)
    late = np.array(bundle["signals"]["typed"], dtype=np.int64)
    for part, ids in subsets(data, lines, nested).items():
        group = [lines[i].group for i in ids]
        local = {k: a[ids] for k, a in results.items()}
        simple_counts = {k: simple(a) for k, a in local.items()}
        base = local["silent"]
        extra = other[ids]
        trials = bound(raw[ids], late[ids], base[:, 0].astype(bool), extra[:, 0].astype(bool))
        comparisons = [(k, "silent") for k in results if k != "silent"]
        comparisons.extend(
            [
                ("typed", "keep_roles"),
                ("typed", "neutral_matched"),
                ("typed", "shuffled_matched"),
                ("typed", "renamed_matched"),
                ("typed", "reference"),
                ("stable_matched", "typed"),
                ("deployed", "reference"),
            ]
        )
        changes = {k: sum(v[i] for i in ids) for k, v in doc["bits"].items()}
        pairs = {a + " vs " + b: paired(local[a], local[b], group) for a, b in comparisons}
        circuits = Counter(states[i] for i in ids)
        report[part] = dict(
            results=simple_counts,
            paired=pairs,
            switches=changes,
            states=dict(circuits),
            bound=trials,
            top_two=int((base[:, 1] | extra[:, 1]).sum()),
            zero_feedback=int((late[ids] == 0).sum()),
            clipped=sum(abs(int(late[i])) == 65535 or raw[i].item() == 65535 for i in ids),
        )
        print(
            part,
            len(ids),
            simple_counts["silent"],
            simple_counts["typed"],
            simple_counts["reference"],
            pairs["typed vs silent"],
            circuits,
            flush=True,
        )
    write(out / "report.json", report)
    # A compact, text-free table for the separate Lean replay of the primary circuit.
    with (out / "trials.csv").open("x") as f:
        for i in range(len(lines)):
            r = [
                int(raw[i]),
                int(late[i]),
                bundle["signals"]["other"][i],
                int(results["silent"][i, 0]),
                int(other[i, 0]),
                int(doc["bits"]["typed"][i]),
                int(doc["bits"]["other_matched"][i]),
                int(results["typed"][i, 0]),
                int(results["stable_matched"][i, 0]),
            ]
            print(",".join(map(str, r)), file=f)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "models", "blind", "reference", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--previous", type=Path)
    run(**vars(p.parse_args()))
