"""Transplant input blocks of a retrained reader on utterances with fixed groups."""

import argparse
from itertools import product
from pathlib import Path
from capability_lab.experiment import check, read, save
from corroboration.evaluate import write
from role_feedback.assessment import summarize, paired
from role_feedback.corpus import fingerprint, sample
from .currents import combine, signals, prompts, restore
from .drift import affected
from .features import WIDTH, ADDED, dictionary, transitions
from .study import MATCHED

BLOCKS = ("word", "group", "edge")


def split(net):
    vocab = net["vocab"]
    rows = net["state"]["rows"]
    m = net["state"]["outputs"]
    check(len(vocab) == len(rows), "width")
    ends = (0, WIDTH, WIDTH + ADDED, len(vocab))
    parts = [(vocab[i:j], rows[i:j]) for i, j in zip(ends[:-1], ends[1:], strict=True)]
    check(
        all(k.startswith("(") for k in parts[0][0])
        and all(k.startswith("C") for k in parts[1][0])
        and parts[2][0] == [k for row in transitions(m) for k in row],
        "unexpected input layout",
    )
    return parts


def transplant(parts, bits, m):
    vocab = []
    rows = []
    for j, b in enumerate(bits):
        keys, weights = parts[b][j]
        vocab.extend(keys)
        rows.extend(weights)
    check(len(set(vocab)) == len(vocab), "address collision")
    return dict(vocab=vocab, state=dict(outputs=m, rows=rows))


def predict(binary, data, observed, series, drift, out):
    lines, truth, rows, config, old = restore(data, observed, "test")
    before = read(drift / "drift.json.gz")
    check(truth is None and fingerprint(lines) == before["inputs"], "changed inputs")
    folders = [series / k for k in ("pair", "stable")]
    bank, last = [dictionary(f) for f in folders]
    types, counts = affected(lines, bank, last)
    check(types == before["types"] and counts == before["changes"], "different subset")
    parts = [split(read(f / "learned.json.gz")) for f in folders]
    check(
        parts[0][0][0] == parts[1][0][0] and parts[0][2][0] == parts[1][2][0],
        "word or edge directory changed",
    )
    m = 1 + 2 * len(config["roles"])
    ids = [row[0] for row in rows]
    qs = prompts(lines, ids, bank, "learned", m)
    answers = {}
    for bits in product(range(2), repeat=3):
        name = "".join(map(str, bits))
        model = transplant(parts, bits, m)
        values = signals(binary, model, qs)
        answers[name] = combine(lines, ids, config, old, values, *MATCHED)
        print(name, len(answers[name]), flush=True)
    check(
        answers["000"] == before["answers"]["aa"] and answers["111"] == before["answers"]["ba"],
        "transplant drift",
    )
    save(
        out / "contacts.json.gz",
        dict(inputs=before["inputs"], counts=counts, names=before["names"], answers=answers),
    )


def assess(data, blind, out):
    doc = read(blind / "contacts.json.gz")
    lines, truth, _ = sample(data, "test", True)
    check(doc["inputs"] == fingerprint(lines), "changed test")
    original = doc["answers"]
    ids = [i for i, n in enumerate(doc["counts"]) if not n]
    groups = [lines[i].group for i in ids]
    endpoints = [i for i in ids if original["000"][i] != original["111"][i]]
    scores = {name: summarize(lines, a, truth, doc["names"])[ids] for name, a in original.items()}
    result = dict(n=len(ids), changed=len(endpoints), cases={})
    for name, rows in scores.items():
        stats = paired(rows, scores["000"], groups)
        stats.update(
            hits=int(rows[:, 0].sum()),
            changed=sum(original["000"][i] != original[name][i] for i in ids),
            reproduced=sum(original[name][i] == original["111"][i] for i in endpoints),
        )
        result["cases"][name] = stats
        print(
            name, stats["hits"], stats["changed"], stats["reproduced"], stats["won"], stats["lost"]
        )
    write(out / "results.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (predict, "binary data observed series drift out"),
        (assess, "data blind out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for name in names.split():
            cmd.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
