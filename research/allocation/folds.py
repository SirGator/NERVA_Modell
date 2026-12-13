"""Cross-fit on old, later and held-out German requests, using only official training rows."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from capability_lab.choice import call
from capability_lab.experiment import check, signature
from corroboration.evaluate import write
from .corpus import partition, draw
from .regulation import predict
from .features import course, vocabulary
from .storage import diagnostic


def split(rows, i):
    group = {r.key: int(draw(r.group, 12981), 16) % 8 for r in rows}
    old = [r for r in rows if group[r.key] not in {i, (i + 1) % 8}]
    new = sorted((r for r in rows if group[r.key] == (i + 1) % 8), key=lambda q: draw(q.key, 12982))
    test = [r for r in rows if group[r.key] == i]
    sets = [{q.group for q in part} for part in (old, new, test)]
    check(sum(map(len, sets)) == len(set.union(*sets)) and all(sets), "overlap or empty")
    return old, new, test


def train(binary, old, new, test, labels, file):
    check(set(labels) == {q.key for q in old + new}, "unexpected supervision")
    vocab = vocabulary(old, "D")
    lesson = course(old, labels, vocab, "D", "margin", 8)
    lesson.update(save=True, probes=[], checkpoints=[])
    (result,) = call(binary, "allocate", [lesson])
    model = dict(vocabulary=vocab, mode="D", configuration=dict(epoch=8), state=result["state"])
    return predict(binary, model, old, new, test, labels, file), signature(lesson)


def trial(args):
    root, binary, out, i = args
    rows, _, y = partition(root, "train", True)
    old, new, test = split(rows, i)
    labels = {q.key: y[q.key] for q in old + new}
    saved, key = train(binary, old, new, test, labels, out / f"fold-{i}.json.gz")
    n, m = len(old), len(old) + len(new)
    check(saved["keys"] == [q.key for q in old + new + test], "order")
    truth = [y[k] for k in saved["keys"]]
    values = {k: v["frames"][0]["probes"] for k, v in saved["results"].items()}
    reference = values["frozen-0"]
    stats = {
        k: {
            name: diagnostic(reference[a:b], r[a:b], truth[a:b])
            for name, a, b in (("old", 0, n), ("new", n, m), ("test", m, len(rows)))
        }
        for k, r in values.items()
    }
    print(
        i,
        n,
        m - n,
        len(test),
        {k: p["old"]["loss"] for k, p in stats.items() if k.endswith("-0")},
        flush=True,
    )
    return dict(training=key, index=i, metrics=stats, held=[r.key for r in test])


def run(root, binary, out, workers):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        trials = list(pool.map(trial, [(root, binary, out, i) for i in range(8)]))
    rows, _, _ = partition(root, "train")
    check(
        sorted(r.key for r in rows) == sorted(k for t in trials for k in t["held"]),
        "missing or repeated holdouts",
    )
    aggregate = {}
    for k, data in trials[0]["metrics"].items():
        aggregate[k] = {}
        for block, fields in data.items():
            seq = [r["metrics"][k][block] for r in trials]
            aggregate[k][block] = {f: sum(v[f] for v in seq) for f in fields}
            aggregate[k][block]["net_by_fold"] = [v["gain"] - v["loss"] for v in seq]
    write(out / "folds.json", dict(summary=aggregate, records=trials))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "binary", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--workers", type=int, choices=(1, 2), default=1)
    run(**vars(p.parse_args()))
