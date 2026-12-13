"""Cross the number of coincidence cells with the information available at recall."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

from allocation.corpus import partition, draw, words
from allocation.storage import plan
from capability_lab.choice import call
from capability_lab.experiment import read, save, check
from corroboration.evaluate import write
from .context import RELAY, channels, cue
from .sources import rows, translated

SIZES = (0, 1, 2, 4, 8, 12, 13, 14, 16, 20, 23, 24, 25, 27, 28, 32, 64, 256)


def samples(data, extra, context):
    training, _, y = partition(data, "train", True)
    texts = {q.key: q.text for q in training}
    classes = defaultdict(set)
    for r in training:
        classes[r.group].add(y[r.key])
    hints = {q.key: q.alternatives for q in rows(data, extra, translated(extra), "train")}
    observed = [
        (r.text, hints[r.key][0], y[r.key])
        for r in training
        if len(classes[r.group]) > 1 and len(hints[r.key]) == 1
    ]
    taught = read(context / "context.json.gz")["transfer"]["train"]
    simulated = [(texts[q], texts[b], j) for q, b, j in taught]
    check(
        len(observed) == 27 and len(simulated) == 28 and all(j == y[b] for q, b, j in taught),
        "cases",
    )
    return {"observed": observed, "simulated": simulated}


def observations(items, mode):
    known = {}
    probes = []
    for a, b, _ in items:
        second = {"first": None, "copy": a, "pair": b}[mode]
        code = cue(channels(a), channels(second, True) if second else [], None)
        text = (words(a), words(second) if second else [])
        check(known.setdefault(tuple(code[1]), text) == text, "address collision")
        probes.append(code)
    return probes


def bound(probes, y):
    counts = defaultdict(Counter)
    for (_, key), t in zip(probes, y, strict=True):
        counts[tuple(key)][t] += 1
    return sorted((max(c.values()) for c in counts.values()), reverse=True)


def orders(n):
    seq = list(range(n))
    yield seq
    yield seq[::-1]
    for seed in range(13101, 13133):
        yield sorted(seq, key=lambda j: draw(str(j), seed))


def summarize(row, y, upper, k):
    frame = row["frames"][0]
    answers = [r["choice"] for r in frame["probes"]]
    n = sum(j is not None for j in answers)
    count = sum(j == t for j, t in zip(answers, y, strict=True))
    check(
        count <= min(upper, n)
        and frame["used"] <= k
        and all(
            r["base"] is None and (r["choice"] is None) == (r["exact"] is None)
            for r in frame["probes"]
        ),
        "non-exact recall",
    )
    return dict(
        correct=count,
        answered=n,
        used=frame["used"],
        evicted=frame["costs"]["evicted"],
        regret=upper - count,
    )


def sweep(binary, items, mode):
    probes = observations(items, mode)
    y = [label for a, b, label in items]
    weights = bound(probes, y)
    plans = [plan("always", k) if k else plan("frozen") for k in SIZES]
    jobs = []
    for ids in orders(len(y)):
        course = [[probes[j], y[j]] for j in ids]
        jobs.append(
            dict(
                op="stream", state=RELAY, plans=plans, phases=[dict(lessons=course, probes=probes)]
            )
        )
    outcomes = call(binary, "allocate", jobs)
    check(len(outcomes) == 34 and all(len(r) == len(SIZES) for r in outcomes), "missing curve")
    result = {}
    trials = {}
    for i, k in enumerate(SIZES):
        upper = sum(weights[:k])
        trials[k] = [summarize(r[i], y, upper, k) for r in outcomes]
        normal, rev, *random = trials[k]
        stats = {}
        for field in normal:
            numbers = [trial[field] for trial in random]
            stats[field] = dict(mean=fmean(numbers), low=min(numbers), high=max(numbers))
        result[k] = dict(
            upper=upper,
            ambiguity=len(y) - sum(weights),
            shortage=sum(weights) - upper,
            normal=normal,
            reversed=rev,
            random=stats,
        )
    return dict(n=len(items), weights=weights, curve=result), trials


def run(binary, data, extra, context, out):
    summary = {}
    saved = {}
    for family, items in samples(data, extra, context).items():
        summary[family] = {}
        saved[family] = {}
        for mode in ("first", "copy", "pair"):
            report, trials = sweep(binary, items, mode)
            summary[family][mode] = report
            saved[family][mode] = trials
            print(
                family,
                mode,
                report["weights"],
                [r["random"]["correct"]["mean"] for r in report["curve"].values()],
            )
        check(
            saved[family]["first"] == saved[family]["copy"]
            and summary[family]["first"] == summary[family]["copy"],
            "copy changed recall",
        )
    write(out / "capacity.json", summary)
    save(out / "curves.json.gz", saved)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "extra", "context", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
