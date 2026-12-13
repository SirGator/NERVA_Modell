"""Join sealed actions and revisions to the targets. No retuning at evaluation time."""

import argparse
from pathlib import Path
import numpy as np
from allocation.corpus import partition
from capability_lab.experiment import read, check, signature
from corroboration.evaluate import write
from .policy import assignments, BUDGETS, choose, mix
from .sources import view
from .dispatch import arrange


def compare(x, y):
    d = np.array(x, dtype=int) - np.array(y, dtype=int)
    rng = np.random.default_rng(13002)
    values = []
    for _ in range(40):
        ids = rng.integers(0, len(d), (100, len(d)))
        values.extend(d[ids].mean(1))
    return dict(
        mean=float(d.mean()),
        interval=np.quantile(values, [0.025, 0.975]).tolist(),
        better=int(sum(d > 0)),
        worse=int(sum(d < 0)),
    )


def measure(early, later, y, selected):
    check(
        len(selected) == len(set(selected)) and all(0 <= i < len(y) for i in selected),
        "invalid selection",
    )
    chosen = set(selected)
    before = np.array([p == t for p, t in zip(early, y, strict=True)])
    outcome = np.array(
        [
            int((b if i in chosen else a) == t)
            for i, (a, b, t) in enumerate(zip(early, later, y, strict=True))
        ]
    )
    plus = int(((outcome == 1) & ~before).sum())
    minus = int(((outcome == 0) & before).sum())
    missed = int(sum(not before[i] for i in chosen))
    changed = sum(early[i] != later[i] for i in chosen)
    check(
        int(outcome.sum()) == int(before.sum()) + plus - minus and plus + minus <= changed,
        "impossible utility",
    )
    return dict(
        asked=len(chosen),
        correct=int(outcome.sum()),
        gain=plus,
        loss=minus,
        net=plus - minus,
        changed=changed,
        errors_found=missed,
        unnecessary=len(chosen) - missed,
        unasked_errors=len(y) - int(before.sum()) - missed,
    ), outcome


def audit(source, first, later):
    a = view(source, "test", "first")
    b = view(source, "test", "second")
    rows = first["rows"]
    check(
        first["inputs"] == signature([(q.key, q.text) for q in a])
        and later["inputs"] == signature([(q.key, q.text) for q in b])
        and [q.key for q in a] == [q.key for q in b] == [r["key"] for r in rows]
        and signature(first) == later["first"]
        and assignments(rows, first["limits"]) == first["actions"],
        "wrong or altered records",
    )
    check(
        [choose(v) for v in first["values"]] == [r["choice"] for r in rows] == later["copy"]
        and [choose(v) for v in later["values"]] == later["second"],
        "wrong signal",
    )
    for mode, order in [("choices", range(len(b))), ("swapped", arrange(a))]:
        check(
            later[mode]
            == [
                choose(mix(x, later["values"][i], first["weight"]))
                for x, i in zip(first["values"], order, strict=True)
            ],
            "changed action",
        )
    return [q.key for q in a]


def evaluate(first, later, y):
    early = [r["choice"] for r in first["rows"]]
    allids = range(len(y))
    conditions, truth = {}, {}
    for k, selected in first["actions"].items():
        r, truth[k] = measure(early, later["choices"], y, selected)
        r["copy"] = measure(early, later["copy"], y, selected)[0]["correct"]
        r["swapped"] = measure(early, later["swapped"], y, selected)[0]["correct"]
        conditions[k] = r
    both = conditions["margin-100"]
    base = conditions["margin-0"]["correct"]
    # With a mandatory count, spend on repairs first and harmful revisions last.
    possible = {
        str(pct): base
        + min(len(y) * pct // 100, both["gain"])
        - max(0, len(y) * pct // 100 - (len(y) - both["loss"]))
        for pct in BUDGETS
    }
    for k, r in conditions.items():
        tail = k.split("-")[-1]
        if tail in possible:
            check(r["correct"] <= possible[tail], "oracle violation")
    contrasts = [
        ("margin-20", "random-20"),
        ("margin-20", "margin-0"),
        ("margin-online", "margin-0"),
        ("margin-100", "margin-0"),
        ("value-20", "margin-20"),
        ("risk-20", "margin-20"),
        ("value-20", "random-20"),
    ]
    stats = {a + " vs " + b: compare(truth[a], truth[b]) for a, b in contrasts if a in truth}
    return dict(
        n=len(y),
        base=base,
        second=measure(early, later["second"], y, allids)[0]["correct"],
        both_wrong=sum(
            a != t and b != t for a, b, t in zip(early, later["choices"], y, strict=True)
        ),
        oracle=possible,
        results=conditions,
        paired=stats,
    ), truth


def run(root, source, first, later, out, reference=None):
    records = {"nerva": (read(first / "first.json.gz"), read(later / "later.json.gz"))}
    if reference:
        records["gelectra"] = (
            read(reference[0] / "first.json.gz"),
            read(reference[1] / "later.json.gz"),
        )
    keys = audit(source, *records["nerva"])
    for early, end in records.values():
        check(audit(source, early, end) == keys, "different ids")
    _, _, gold = partition(root, "test", True)
    y = [gold[k] for k in keys]
    report, answers = {}, {}
    for name, pair in records.items():
        report[name], answers[name] = evaluate(*pair, y)
        r = report[name]
        print(
            name,
            r["base"],
            r["second"],
            {
                k: t["correct"]
                for k, t in r["results"].items()
                if k.endswith("-20") or k in ("margin-100", "margin-online")
            },
        )
    if reference:
        report["comparison"] = {
            k: compare(answers["nerva"][k], answers["gelectra"][k])
            for k in ["margin-0", "margin-20", "margin-100"]
        }
    write(out / "report.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "source", "first", "later", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--reference", nargs=2, type=Path)
    run(**vars(p.parse_args()))
