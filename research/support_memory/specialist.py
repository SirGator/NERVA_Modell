"""Cross-fit a support reader for the continued review extractor."""

import argparse
from pathlib import Path
from capability_lab.experiment import read, signature, check
from corroboration.evaluate import write
from event_memory.network import save_net
from revision_memory.extract import suggest
from revision_memory.course import correct
from .regions import train_reader
from .corpus import inputs, labels
from .cues import shared, anchored, addresses, rank
from .learning import fit


def local(q, t, df):
    raw = q["tokens"]
    ask, context, parts, _ = shared(q["question"], raw, df)
    focus = anchored(raw, df, parts, t["spans"][0])
    gaps = t["gaps"]
    gap = rank(gaps[1]) if len(gaps) > 1 else 12
    length = t["spans"][0][1] - t["spans"][0][0]
    confidence = addresses(
        [f"gap{i}={rank(d)}" for i, d in enumerate(gaps)]
        + [f"cut{j}={int(gap > j)}" for j in range(12)]
        + [f"sizegap={min(length, 10)},{gap}"]
    )
    return sorted(ask | context | focus | confidence)


def folds(x):
    groups = sorted({v["group"] for v in x}, key=lambda v: signature([22014, v]))
    key = {v: j % 3 for j, v in enumerate(groups)}
    return [key[v["group"]] for v in x]


def crossfit_reviews(binary, old, x, y):
    group = folds(x)
    rows = [None] * len(x)
    audit = []
    for f in range(3):
        ii = [i for i, g in enumerate(group) if g != f]
        jj = [i for i, g in enumerate(group) if g == f]
        check(
            not {x[i]["group"] for i in ii}.intersection(x[j]["group"] for j in jj), "shared review"
        )
        net = train_reader(binary, old, [x[i] for i in ii], [y[i] for i in ii], "continued")
        pred = suggest(binary, net, [x[j] for j in jj])
        for j, t in zip(jj, pred, strict=True):
            rows[j] = t
        audit.append(
            dict(
                net=signature(net),
                train=len(ii),
                held=len(jj),
                indices=signature(jj),
                tips=signature(pred),
            )
        )
        print("review fold", f, len(ii), len(jj), flush=True)
    check(all(rows), "missing predictions")
    return rows, audit


def teach(binary, old, data, cache, out):
    x = inputs(old, data, "reviews_train")
    y = labels(old, data, "reviews_train", x)
    df = read(cache / "frequency.json.gz")
    rows, audit = crossfit_reviews(binary, old, x, y)
    bits = [local(q, t, df) for q, t in zip(x, rows, strict=True)]
    outcomes = [
        ("correct" if 0 in correct("paragraph", q, t, g) else "missed")
        if g["present"]
        else "absent"
        for q, t, g in zip(x, rows, y, strict=True)
    ]
    name = "specialist"
    m = fit(binary, "reviews_train", name, bits, outcomes, signature(df))
    save_net(out, name, m)
    write(
        out / "folds.json",
        dict(audit=audit, correct=outcomes.count("correct"), absent=outcomes.count("absent")),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("binary", "old", "data", "cache", "out"):
        p.add_argument(key, type=Path)
    teach(**vars(p.parse_args()))
