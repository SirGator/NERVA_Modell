"""Generate teaching events from predictions of classifiers trained on disjoint components."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from allocation.corpus import partition
from allocation.features import course, vocabulary, encode, features
from allocation.freeze import verify
from capability_lab.choice import call
from capability_lab.experiment import check, save, signature
from corroboration.evaluate import read
from .sources import view


def coverage(text, vocab):
    active = features(text, "D")

    def known(kind):
        f = [x for x in active if x[0] == kind]
        return sum(x in vocab for x in f) / max(1, len(f))

    return dict(
        words=known("W"),
        chars=known("C"),
        size=sum(x in vocab for x in active),
        length=sum(x.startswith("W") for x in active),
    )


def probe(binary, model, items):
    cues = encode(items, model["vocabulary"], "D")
    (answer,) = call(binary, "allocate", [dict(op="probe", state=model["state"], probes=cues)])
    verify(model["state"], cues, answer)
    return answer["currents"]


def fold(args):
    data, source, binary, out, n = args
    groups = read(source / "groups.json")
    rows, _, y = partition(data, "train", True)
    check(set(groups) == set(y), "wrong components")
    old = [q for q in rows if groups[q.key] != n]
    first = [r for r in view(source, "train", "first") if groups[r.key] == n]
    second = [r for r in view(source, "train", "second") if groups[r.key] == n]
    ids = [q.key for q in first]
    check(ids and ids == [q.key for q in second] and not set(ids) & {r.key for r in old}, "leak")
    vocab = vocabulary(old, "D")
    job = course(old, {q.key: y[q.key] for q in old}, vocab, "D", "margin", 8)
    job.update(save=True, probes=[], checkpoints=[])
    (reply,) = call(binary, "allocate", [job])
    model = dict(vocabulary=vocab, state=reply["state"])
    volt = probe(binary, model, first + second)
    m = len(first)
    lookup = set(vocab)
    records = dict(
        id=n,
        keys=ids,
        course=signature(job),
        train=len(old),
        first=volt[:m],
        second=volt[m:],
        attributes=[coverage(q.text, lookup) for q in first],
        targets=[y[k] for k in ids],
    )
    save(out / f"fold-{n}.json.gz", records)
    print(n, len(old), m, flush=True)
    return ids


def run(data, source, binary, out, workers):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        folds = list(pool.map(fold, [(data, source, binary, out, n) for n in range(8)]))
    keys = sorted(k for f in folds for k in f)
    check(keys == sorted(q.key for q in view(source, "train", "first")), "cross-fit mismatch")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "source", "binary", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--workers", type=int, choices=(1, 2), default=1)
    run(**vars(p.parse_args()))
