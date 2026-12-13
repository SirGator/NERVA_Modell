"""Mask the two writers. Store judgments before joining them to identities."""

import argparse
from collections import Counter
from pathlib import Path
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import write, read as load
from .corpus import fields
from .reference import select, verify


def comparison(base, study, external):
    items = read(base / "test.json.gz")
    inputs = select(read(base / "train.json.gz"), items)
    qwen = verify(inputs, [load(external / f"{i:04d}.json") for i in range(len(inputs))])
    check(qwen == load(external / "qwen.json"), "reference mismatch")
    responses = read(study / "test_responses.json.gz")
    check(responses["plans"] == signature(items), "different test frames")
    selected = {
        q["key"]: r["outputs"][r["choice"]]["text"]
        for q, r in zip(items, responses["rows"], strict=True)
    }
    return [(q, dict(nerva=selected[q["key"]], qwen=qwen[q["key"]])) for q in inputs]


def mix(base, study, external, out):
    inputs = comparison(base, study, external)
    visible = []
    keys = []
    for q, answers in inputs[:8] + inputs[48:56]:
        shown = sorted(answers, key=lambda name: signature(["19002", q["key"], name]))
        visible.append(dict(input=fields(q["frame"]), pair=[answers[k] for k in shown]))
        keys.append(dict(key=q["key"], known=q["known"], systems=shown))
    write(out / "masked.json", visible)
    write(out / "key.json", keys)


def reveal(cards, judgments, out):
    ratings = load(judgments)
    check(signature(load(cards / "masked.json")) == ratings["id"], "wrong batch")
    stats = Counter()
    for assignment, pair in zip(load(cards / "key.json"), ratings["ratings"], strict=True):
        for name, code in zip(assignment["systems"], pair, strict=True):
            check(code in ("00", "01", "10", "11"), "invalid rating")
            group = "known" if assignment["known"] else "novel"
            for k in (name, name + "_" + group):
                stats[k + "_n"] += 1
                stats[k + "_faithful"] += int(code[0])
                stats[k + "_readable"] += int(code[1])
                stats[k + "_both"] += code == "11"
    print(dict(stats))
    write(out / "review.json", dict(stats))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in ((mix, "base study external out"), (reveal, "cards judgments out")):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
