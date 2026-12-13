"""Compare the deployed CLI reader with sealed proposals, then evaluate raw text by character spans."""

import argparse
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write, read as load
from .ask import parse_text, infer, present
from .assessment import paired, simple
from .corpus import sample, fingerprint


def positions(q, spans):
    return [(q.offsets[a][0], q.offsets[b - 1][1], r) for a, b, r in spans]


def predict(binary, data, folder, snapshots, out):
    corpus = "mtop" if data.is_file() else "massive"
    lines, truth, _ = sample(data, "test")
    check(truth is None, "test targets")
    raw = [parse_text(q.text, corpus, key=q.key) for q in lines]
    different = [i for i, (q, r) in enumerate(zip(lines, raw, strict=True)) if q != r]
    check(all(q.text == r.text for q, r in zip(lines, raw, strict=True)), "offset normalization")
    requests = lines + [raw[i] for i in different]
    answers, traces, names = infer(binary, folder, requests, corpus)
    n = len(lines)
    recorded = read(snapshots / "paths.json.gz")
    check(recorded["selection"] == signature(load(folder / "tuning/choice.json")), "changed choice")
    check(recorded["inputs"] == fingerprint(lines), "changed inputs")
    check(answers[:n] == recorded["answers"]["chosen"], "application differs from batch")
    rows = [
        present(q, a, t, names, corpus, True)
        for q, a, t in zip(requests, answers, traces, strict=True)
    ]
    original = rows[:n]
    current = original.copy()
    for i, row in zip(different, rows[n:], strict=True):
        current[i] = row
    save(
        out / "application.json.gz",
        dict(original=original, current=current, different=different, inputs=fingerprint(lines)),
    )
    print(
        "verified",
        n,
        "different tokens",
        len(different),
        "switches",
        sum(row["decision"]["switched"] for row in current),
        flush=True,
    )


def evaluate(line, row, truth):
    intent, marks = truth[line.key]
    predicted = [(m["start"], m["end"], m["role"]) for m in row["arguments"]]
    for m in row["arguments"]:
        check(line.text[m["start"] : m["end"]] == m["text"], "wrong original fragment")
    expected = positions(line, marks)
    right = row["intent"] == intent
    roles = predicted == expected
    return (
        right and roles,
        right,
        roles,
        2 * len(set(expected) & set(predicted)),
        len(expected) + len(predicted),
    )


def assess(data, sealed, out):
    doc = read(sealed / "application.json.gz")
    lines, truth, _ = sample(data, "test", True)
    check(doc["inputs"] == fingerprint(lines), "different inputs")

    def score(key):
        return np.array(
            [evaluate(q, row, truth) for q, row in zip(lines, doc[key], strict=True)],
            dtype=np.int64,
        )

    def meaning(row):
        return row["intent"], row["arguments"]

    a, b = score("current"), score("original")
    report = dict(
        token_changes=len(doc["different"]),
        answer_changes=sum(
            meaning(x) != meaning(y) for x, y in zip(doc["original"], doc["current"], strict=True)
        ),
        current=simple(a),
        original=simple(b),
        paired=paired(a, b, [q.group for q in lines]),
    )
    write(out / "application.json", report)
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for name, fn, args in [
        ("predict", predict, "binary data folder snapshots out"),
        ("assess", assess, "data sealed out"),
    ]:
        cmd = sub.add_parser(name)
        cmd.set_defaults(fn=fn)
        for arg in args.split():
            cmd.add_argument(arg, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
