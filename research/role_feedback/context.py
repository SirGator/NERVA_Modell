"""Eight disjoint-group estimates and one full first-stage classifier for a new ontology."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from allocation.corpus import draw
from allocation.features import course, vocabulary
from capability_lab.choice import call
from capability_lab.experiment import check, signature, save
from clarification.crossfit import probe
from .corpus import training


def offer(v):
    a = np.asarray(v, dtype=np.float32)
    check(a.ndim == 1 and len(a) >= 2 and np.isfinite(a).all(), "invalid voltages")
    i, j = np.argsort(-a, kind="stable")[:2].tolist()
    if a[i] - a[j] <= np.float32(1e-6) * max(np.float32(1), abs(a[i])):
        return None, None
    return i, j


def classifier(binary, lines, intents, targets):
    vocab = vocabulary(lines, "D")
    req = course(lines, targets, vocab, "D", "margin", 8)
    req.update(outputs=len(intents), save=True, probes=[], checkpoints=[])
    check(len(req["lessons"]) == len(lines), "missing examples")
    (r,) = call(binary, "allocate", [req])
    return dict(
        vocabulary=vocab, names=intents, mode="D", training=signature(req), state=r["state"]
    )


def fold(args):
    binary, data, i = args
    lines, intents, _, truth = training(data)
    groups = {q.group: int(draw(q.group, 14002), 16) % 8 for q in lines}
    fit = [q for q in lines if groups[q.group] != i]
    held = [q for q in lines if groups[q.group] == i]
    check(held and {q.group for q in fit}.isdisjoint(q.group for q in held), "group leak")
    model = classifier(binary, fit, intents, {q.key: truth[q.key][0] for q in fit})
    values = probe(binary, model, held)
    result = {q.key: offer(v)[0] for q, v in zip(held, values, strict=True)}
    print("fold", i, len(result), flush=True)
    return dict(id=i, predictions=result, course=model["training"])


def run(binary, data, out):
    with ProcessPoolExecutor(max_workers=2) as pool:
        folds = list(pool.map(fold, [(binary, data, i) for i in range(8)]))
    rows, intents, _, truth = training(data)
    check(sorted(k for f in folds for k in f["predictions"]) == sorted(truth), "incomplete folds")
    save(out / "contexts.json.gz", folds)
    model = classifier(binary, rows, intents, {k: y for k, (y, _) in truth.items()})
    save(out / "best.json.gz", model)
    print("base", len(rows), len(intents), sum(len(row) for row in model["state"]["rows"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
