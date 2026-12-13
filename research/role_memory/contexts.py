"""Generate intent signals using eight independent native training courses."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from allocation.corpus import partition, draw
from allocation.features import course, vocabulary
from clarification.crossfit import probe
from clarification.policy import choose
from capability_lab.choice import call
from capability_lab.experiment import signature, check, save


def fold(args):
    binary, data, idx = args
    lines, _, truth = partition(data, "train", True)
    group = {r.group: int(draw(r.group, 14002), 16) % 8 for r in lines}
    train = [q for q in lines if group[q.group] != idx]
    held = [q for q in lines if group[q.group] == idx]
    check(
        held and train and not {x.group for x in train}.intersection(x.group for x in held),
        "group leak",
    )
    vocab = vocabulary(train, "D")
    lesson = course(train, {q.key: truth[q.key] for q in train}, vocab, "D", "margin", 8)
    lesson.update(save=True, probes=[], checkpoints=[])
    (reply,) = call(binary, "allocate", [lesson])
    v = probe(binary, dict(state=reply["state"], vocabulary=vocab), held)
    result = {q.key: choose(r) for q, r in zip(held, v, strict=True)}
    print(idx, len(train), len(held), flush=True)
    return dict(id=idx, predictions=result, course=signature(lesson))


def run(binary, data, out):
    with ProcessPoolExecutor(max_workers=2) as pool:
        folds = list(pool.map(fold, [(binary, data, i) for i in range(8)]))
    rows, _, _ = partition(data, "train")
    ids = sorted(k for f in folds for k in f["predictions"])
    check(ids == sorted(q.key for q in rows), "missing contexts")
    save(out / "contexts.json.gz", folds)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
