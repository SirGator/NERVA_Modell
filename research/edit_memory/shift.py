"""Robustness to a changing source. The scorer alone sees the environments."""

import argparse
from pathlib import Path

import numpy as np
from document_memory import corpus as files
from passage_memory import corpus as c
from . import native, regime


PAIRS = [
    [(0.008, 0.22), (0.30, 0.05)],
    [(0.018, 0.105), (0.245, 0.29)],
    [(0.012, 0.18), (0.26, 0.18)],
    [(0.075, 0.025), (0.075, 0.33)],
]
N, T = 1024, 256
SHARE = {"joint": 0, "renew": 1 / 64, "erase": 1 / 64, "fast": 1 / 16, "uniform": 1}
MODES = (*SHARE, "immediate")


def prepare(out):
    rng = np.random.default_rng(9521)
    events, targets, switches = [], [], []
    for side in (None, 0, 1):
        for pair in PAIRS:
            flips = np.zeros((N, T), dtype=bool)
            if side is None:
                flips[:, 1:] = rng.random((N, T - 1)) < 1 / 48
                first = rng.integers(2, size=(N, 1))
                process = (first + flips.cumsum(axis=1)) % 2
                p, q = np.moveaxis(np.asarray(pair)[process], -1, 0)
            else:
                p, q = pair[side]
            truth = (rng.random((N, T)) < p).cumsum(axis=1) % 2
            obs = truth ^ (rng.random((N, T)) < q)
            events.append(np.pad(obs, ((0, 0), (1, 0))))
            targets.append(truth)
            switches.append(flips)
    for name, value in (("streams", events), ("targets", targets), ("switches", switches)):
        np.save(out / (name + ".npy"), np.asarray(value, dtype=np.uint8), allow_pickle=False)


def reference(events):
    # Independent batched recurrence. All five filters see identical bits.
    p = np.repeat([1 / 128, 1 / 32, 1 / 8, 3 / 8], 5)
    q = np.tile([0.0, 1 / 16, 1 / 8, 1 / 4, 3 / 8], 4)
    h = np.array(list(SHARE.values()))[:, None, None]
    x = np.full((len(SHARE), len(events), len(q)), 1 / len(q))
    y = np.zeros_like(x)
    winner = np.zeros(x.shape[:2], dtype=np.uint8)
    history = []
    for obs in events[:, 1:].T:
        mx = x.mean(axis=-1, keepdims=True)
        my = y.mean(axis=-1, keepdims=True)
        mx[2] = my[2] = (mx[2] + my[2]) / 2
        a, b = (1 - h) * x + h * mx, (1 - h) * y + h * my
        emission = np.where(obs[:, None] == 0, 1 - q, q)
        x, y = ((1 - p) * a + p * b) * emission, ((1 - p) * b + p * a) * (1 - emission)
        z = (x + y).sum(axis=-1, keepdims=True)
        x /= z
        y /= z
        signal = (y - x) * (2**20)
        voltage = (np.sign(signal) * np.floor(abs(signal) + 0.5)).sum(axis=-1)
        winner = np.where(voltage == 0, winner, voltage > 0)
        history.append(winner)
    return np.stack(history, axis=-1)


def run(trace, streams, out):
    inputs = np.load(streams, allow_pickle=False)
    c.check(
        inputs.shape == (12, N, T + 1) and not inputs[:, :, 0].any() and inputs.max() == 1,
        "bad inputs",
    )
    results = []
    for i, events in enumerate(inputs):
        values = np.asarray(
            native.request(trace, kind="vary", streams=events.tolist()), dtype=np.uint8
        )
        expected = reference(events)
        c.check(
            np.array_equal(values, expected), f"native and independent replay disagree in case {i}"
        )
        results.append(np.concatenate([values, events[None, :, 1:]], axis=0))
        print("verified", i + 1, values.size, flush=True)
    np.save(out, np.stack(results, axis=1), allow_pickle=False)


def paired(first, other, draws):
    d = first.astype(np.int8) - other
    units = d.mean(axis=(0, 2))
    bounds = np.quantile(units[draws].mean(axis=1), [0.025, 0.975])
    return dict(delta=float(units.mean()), interval=bounds.tolist())


def evaluate(folder, out):
    truth, process, pred = (
        np.load(folder / (k + ".npy"), allow_pickle=False)
        for k in ("targets", "switches", "predictions")
    )
    c.check(
        truth.shape == process.shape == (12, N, T) and pred.shape == (6, 12, N, T), "bad series"
    )
    change = np.diff(truth.astype(int), axis=-1, prepend=0) != 0
    early = process[:4].astype(bool)
    for lag in range(1, 8):
        early[:, :, lag:] |= process[:4, :, :-lag].astype(bool)
    draws = np.random.default_rng(9522).integers(N, size=(2000, N))
    table = {}
    success = pred == truth
    for name, v in zip(MODES, success, strict=True):
        table[name] = dict(
            moving=regime.describe(v[:4], change[:4]),
            fixed=regime.describe(v[4:], change[4:]),
            early=float(v[:4][early].mean()),
            rates=v.mean(axis=(1, 2)).tolist(),
            moving_vs_joint=paired(v[:4], success[0, :4], draws),
            fixed_vs_joint=paired(v[4:], success[0, 4:], draws),
            moving_vs_erase=paired(v[:4], success[2, :4], draws),
            moving_vs_copy=paired(v[:4], success[-1, :4], draws),
        )
        print(
            name,
            *(round(x, 6) for x in (v[:4].mean(), v[4:].mean(), table[name]["early"])),
            flush=True,
        )
    files.write(
        out,
        dict(
            pairs=PAIRS,
            moving=int(early.size),
            early=int(early.sum()),
            fixed=int(truth[4:].size),
            scores=table,
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for fn, fields in ((prepare, "out"), (run, "trace streams out"), (evaluate, "folder out")):
        s = subs.add_parser(fn.__name__)
        for field in fields.split():
            s.add_argument(field, type=Path)
    opt = vars(p.parse_args())
    {f.__name__: f for f in (prepare, run, evaluate)}[opt.pop("action")](**opt)
