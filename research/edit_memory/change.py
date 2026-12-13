"""Separate observed teaching events from hidden switches and evaluate after replay."""

import argparse
from pathlib import Path
import numpy as np

from passage_memory import corpus as c
from document_memory import corpus as files
from . import native


LIMITS = [1, 2, 3, 4, 8]
LAWS = [dict(fixed=f, cap=k) for f in (False, True) for k in LIMITS]
CONDITIONS = [(change, noise) for change in (0.02, 0.2) for noise in (0.0, 0.15, 0.35)]


def generate(folder, split, out):
    inputs = files.read(folder / (split + "-inputs.json"))
    values = [a for _, a in inputs["lessons"]]
    n = len(values)
    pairs = []
    for i, a in enumerate(values):
        b = next(values[(i + j) % n] for j in range(1, n) if values[(i + j) % n] != a)
        pairs.append([a, b])
    files.write(out / "values.json", pairs)
    rng = np.random.default_rng(dict(fit=9405, dev=9406, test=9407)[split])
    observed, hidden = [], []
    for probability, noise in CONDITIONS:
        flip = rng.random((n, 128)) < probability
        target = np.cumsum(flip, axis=1) % 2
        wrong = rng.random((n, 128)) < noise
        observed.append(np.pad(target ^ wrong, ((0, 0), (1, 0))))
        hidden.append(target)
    np.save(out / "streams.npy", np.asarray(observed, dtype=np.uint8), allow_pickle=False)
    np.save(out / "targets.npy", np.asarray(hidden, dtype=np.uint8), allow_pickle=False)


def reference(observed, cap, fixed):
    # Independent binary special case. Consecutive differing symbols must
    # then all denote the same rival until an update takes place.
    current = observed[..., 0].copy()
    level = np.full_like(current, cap if fixed else 1)
    pending = np.zeros_like(current)
    result = []
    for event in observed[..., 1:].transpose(2, 0, 1):
        keep = current == event
        pending = np.where(keep, 0, pending + 1)
        switch = pending >= level
        current = np.where(switch, event, current)
        pending[switch] = 0
        if not fixed:
            level = np.where(switch, 1, np.minimum(cap, level + keep))
        result.append(current)
    return np.stack(result, axis=-1)


def apply(binary, streams, out):
    records = np.load(streams, allow_pickle=False)
    c.check(
        records.ndim == 3
        and records.shape[0] == 6
        and records.shape[2] == 129
        and records.max() <= 1
        and not records[:, :, 0].any(),
        "bad stream",
    )
    results = []
    for condition in records:
        raw = native.request(binary, kind="replay", laws=LAWS, streams=condition.tolist())
        results.append(np.asarray(raw, dtype=np.uint8))
    predictions = np.stack(results, axis=1)
    for data, law in zip(predictions, LAWS, strict=True):
        check = reference(records, **law)
        c.check(np.array_equal(check, data), "inconsistent threshold")
    np.save(out, predictions, allow_pickle=False)
    print("verified", predictions.size, flush=True)


def statistics(folder):
    target = np.load(folder / "targets.npy", allow_pickle=False)
    selected = np.load(folder / "predictions.npy", allow_pickle=False)
    c.check(selected.shape == (len(LAWS), *target.shape), "missing prediction")
    correct = selected == target
    changed = np.diff(target.astype(int), axis=2, prepend=0) != 0
    return correct, changed


def report(correct, changes):
    def rates(y, s):
        return dict(
            accuracy=float(y.mean()),
            after_switch=float(y[s].mean()),
            stable=float(y[~s].mean()),
            switches=int(s.sum()),
        )

    by_case = [
        dict(drift=d, noise=n, **rates(y, s))
        for y, s, (d, n) in zip(correct, changes, CONDITIONS, strict=True)
    ]
    return dict(**rates(correct, changes), conditions=by_case)


def tune(dev, out):
    correct, changes = statistics(dev)
    means = correct.mean(axis=(1, 2, 3))
    chosen = dict(
        immediate=0, adaptive=int(np.argmax(means[:5])), fixed=5 + int(np.argmax(means[5:]))
    )
    files.write(
        out,
        dict(
            laws=LAWS,
            chosen=chosen,
            default=LAWS[chosen["adaptive"]],
            development=[report(v, changes) for v in correct],
        ),
    )
    print("chosen", chosen, "dev", means.round(5).tolist(), flush=True)


def evaluate(test, plan, out):
    conf = files.read(plan)
    correct, changes = statistics(test)
    choices = conf["chosen"]
    c.check(conf["laws"] == LAWS and np.array_equal(correct[0], correct[5]), "changed rules")
    result = {name: dict(law=LAWS[i], **report(correct[i], changes)) for name, i in choices.items()}
    for name in ("immediate", "fixed"):
        a = correct[choices["adaptive"]]
        b = correct[choices[name]]
        per_address = (a.astype(float) - b).mean(axis=(0, 2))
        rng = np.random.default_rng(9408)
        draws = rng.integers(len(per_address), size=(2000, len(per_address)))
        interval = np.quantile(per_address[draws].mean(axis=1), [0.025, 0.975])
        result["vs_" + name] = dict(delta=float(per_address.mean()), interval=interval.tolist())
    files.write(
        out, dict(cases=changes.size, summary=result, all=[report(v, changes) for v in correct])
    )
    print("test", changes.size, {k: round(result[k]["accuracy"], 5) for k in choices}, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for key, fields in (
        ("prepare", ("folder", "split", "out")),
        ("run", ("binary", "streams", "out")),
        ("select", ("dev", "out")),
        ("evaluate", ("test", "plan", "out")),
    ):
        s = subs.add_parser(key)
        for field in fields:
            s.add_argument(field, type=str if field == "split" else Path)
    args = vars(p.parse_args())
    fn = dict(prepare=generate, run=apply, select=tune, evaluate=evaluate)[args.pop("action")]
    fn(**args)
