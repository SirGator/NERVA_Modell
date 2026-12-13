"""Only after locking responses, evaluate exact retention, transfer and locality."""

import argparse
from collections import Counter
from pathlib import Path

import numpy as np
from passage_memory import corpus as c
from document_memory import corpus as files
from . import infer


ROLES = ("self", "same", "changed", "unrelated", "related")
TRANSFER = ("changed", "unrelated", "related")
WEIGHTS = [0.5, 0.25, 0.25]


def interval(values):
    return [float(v) for v in np.quantile(values, [0.025, 0.975])]


def summary(keys, tasks):
    groups = sorted(set(keys))
    mapping = {k: i for i, k in enumerate(groups)}
    grouped = np.zeros((len(groups), 3, 2), dtype=np.int64)
    for (row, role), correct in tasks.items():
        if role in TRANSFER:
            grouped[mapping[keys[row]], TRANSFER.index(role)] += [int(correct), 1]
    total = grouped.sum(axis=0)
    rng = np.random.default_rng(9404)
    indices = rng.integers(len(groups), size=(2000, len(groups)))
    counts = grouped[indices].sum(axis=1)
    c.check((counts[:, :, 1] > 0).all(), "empty bootstrap group")
    rates = counts[:, :, 0] / counts[:, :, 1]
    overall = np.dot(total[:, 0] / total[:, 1], WEIGHTS)
    return float(overall), rates @ WEIGHTS


def assess(folder, bank, answers, split="test", modes=infer.MODES):
    tasks = files.read(folder / (split + "-inputs.json"))
    gold = files.read(folder / (split + "-labels.json"))
    lessons = tasks["lessons"]
    expected = Counter(k for _, k in gold)
    n = len(lessons)
    keys = [None] * n
    table = {k: {} for k in modes}
    same_text = Counter()
    c.check(
        bank["n"] == len(bank["responses"]) and [s for _, s in lessons] == bank["responses"][:n],
        "wrong answer bank",
    )
    for q, (idx, kind), event, out in zip(
        tasks["queries"], gold, bank["events"], answers, strict=True
    ):
        c.check(kind in ROLES and 0 <= idx < n, "unknown case")
        if kind == "unrelated":
            keys[idx] = q
        if kind in ("same", "self"):
            c.check(lessons[idx][0] == q and event["exact"] == idx, "missing exact match")
        else:
            c.check(event["exact"] is None, "test query was a lesson")
        for mode, results in table.items():
            address = out["choices"][mode]
            answer = out["responses"][mode]
            c.check(
                address is None or type(address) is int and 0 <= address < bank["n"],
                "bad answer index",
            )
            c.check(
                answer == (None if address is None else bank["responses"][address]),
                "different output",
            )
            correct = address is None if kind in ("unrelated", "related") else address == idx
            c.check((idx, kind) not in results, "duplicate measurement")
            results[idx, kind] = (correct, address is not None)
            if kind == "changed":
                same_text[mode] += int(answer == lessons[idx][1])
    c.check(
        None not in keys
        and expected["self"] == n
        and expected["same"] + expected["changed"] == n
        and expected["unrelated"] == expected["related"] == n
        and len(gold) == 4 * n,
        "incomplete test",
    )
    results = {}
    samples = {}
    for mode, cases in table.items():
        parts = {}
        for role in ROLES:
            vs = [r for (j, k), r in cases.items() if k == role]
            parts[role] = dict(
                n=len(vs), correct=sum(int(v[0]) for v in vs), accepted=sum(int(v[1]) for v in vs)
            )
        value, distribution = summary(keys, {k: v[0] for k, v in cases.items()})
        samples[mode] = distribution
        results[mode] = dict(
            utility=value,
            interval=interval(distribution),
            roles=parts,
            transfer_text=same_text[mode],
        )
    for mode, r in results.items():
        r["versus_cos"] = dict(
            delta=r["utility"] - results["cos"]["utility"],
            interval=interval(samples[mode] - samples["cos"]),
        )
    return dict(lessons=n, group_count=len(set(keys)), addresses=bank["n"], methods=results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "blind", "out"):
        p.add_argument(name, type=Path)
    opt = p.parse_args()
    for part in ("large", "small"):
        r = assess(
            opt.folder,
            files.read(opt.blind / (part + ".json")),
            files.read(opt.blind / (part + "-answers.json")),
        )
        files.write(opt.out / (part + ".json"), r)
        for k, v in r["methods"].items():
            print(
                part,
                k,
                round(v["utility"], 4),
                [v["roles"][s]["correct"] for s in TRANSFER],
                v["transfer_text"],
                [round(x, 4) for x in v["versus_cos"]["interval"]],
            )
