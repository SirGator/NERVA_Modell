"""Online adaptation to unknown source persistence with held-out continuous rates."""

import argparse
from pathlib import Path
import numpy as np

from passage_memory import corpus as c
from document_memory import corpus as files
from . import native, shift, regime

N, T = 1024, 512
HAZARD = [0.0, 1 / 96, 1 / 24, 1 / 8]
MODES = ("joint", "renew", "fast", "adaptive", "mean", "immediate")


def prepare(out):
    rng = np.random.default_rng(9531)
    events, targets = [], []
    for h in HAZARD:
        shape = (N, T)
        reset = rng.random(shape) < h
        reset[:, 0] = True
        current = np.maximum.accumulate(np.where(reset, np.arange(T), 0), axis=1)
        p = np.exp(rng.uniform(np.log(0.004), np.log(0.35), size=shape))
        q = rng.uniform(0.0, 0.37, size=shape)
        flip = rng.random(shape) < np.take_along_axis(p, current, axis=1)
        error = rng.random(shape) < np.take_along_axis(q, current, axis=1)
        truth = flip.cumsum(axis=1) % 2
        events.append(np.pad(truth ^ error, ((0, 0), (1, 0))))
        targets.append(truth)
    for name, value in (("streams", events), ("targets", targets)):
        np.save(out / (name + ".npy"), np.asarray(value, dtype=np.uint8), allow_pickle=False)


def reference(events):
    # Independently accumulate unnormalised log likelihoods rather than
    # sharing the native centred recurrence. Check all five readouts.
    p = np.repeat([1 / 128, 1 / 32, 1 / 8, 3 / 8], 5)
    q = np.tile([0.0, 1 / 16, 1 / 8, 1 / 4, 3 / 8], 4)
    h = np.array([0.0, 1 / 64, 1 / 16])[:, None, None]
    x = np.full((3, len(events), len(q)), 1 / len(q))
    y = np.zeros_like(x)
    weights = np.full((3, len(events)), 1 / 3)
    losses = np.zeros_like(weights)
    winner = np.zeros((5, len(events)), dtype=np.uint8)
    history = []
    for symbol in events[:, 1:].T:
        a = (1 - h) * x + h * x.mean(axis=-1, keepdims=True)
        b = (1 - h) * y + h * y.mean(axis=-1, keepdims=True)
        emission = np.where(symbol[:, None] == 0, 1 - q, q)
        x, y = ((1 - p) * a + p * b) * emission, ((1 - p) * b + p * a) * (1 - emission)
        z = (x + y).sum(axis=-1)
        losses -= np.log(z)
        x /= z[:, :, None]
        y /= z[:, :, None]
        weights = np.exp(losses.min(axis=0) - losses)
        weights /= weights.sum(axis=0)
        diff = y - x
        joined = (diff * weights[:, :, None]).sum(axis=0)
        currents = np.concatenate([diff, joined[None], diff.mean(axis=0, keepdims=True)]) * 2**20
        voltage = (np.sign(currents) * np.floor(abs(currents) + 0.5)).sum(axis=-1)
        winner = np.where(voltage == 0, winner, voltage > 0)
        history.append(winner)
    mixture = np.log(3.0) - np.logaddexp.reduce(-losses, axis=0)
    return (
        np.stack(history, axis=-1).transpose(1, 0, 2),
        np.vstack([losses, mixture]).T,
        weights.T,
    )


def run(trace, streams, out):
    inputs = np.load(streams, allow_pickle=False)
    c.check(
        inputs.shape == (len(HAZARD), N, T + 1) and not inputs[:, :, 0].any() and inputs.max() == 1,
        "bad inputs",
    )
    results, losses, weights = [], [], []
    for i, events in enumerate(inputs):
        rows = native.request(trace, kind="compare", streams=events.tolist())
        values = np.asarray([r["answers"] for r in rows], dtype=np.uint8)
        loss = np.asarray([r["losses"] for r in rows])
        final = np.asarray([r["weights"] for r in rows])
        expected, logs, post = reference(events)
        c.check(np.array_equal(values, expected), f"readout mismatch {i}")
        c.check(np.allclose(loss, logs, atol=1e-9, rtol=0.0), f"cumulative loss mismatch {i}")
        c.check(np.allclose(final, post, atol=1e-10, rtol=0.0), f"weight mismatch {i}")
        c.check(
            np.all(loss[:, -1] - loss[:, :3].min(axis=1) <= np.log(3.0) + 1e-9), "sequence bound"
        )
        results.append(np.concatenate([values.transpose(1, 0, 2), events[None, :, 1:]], axis=0))
        losses.append(loss)
        weights.append(final)
        print("verified", i + 1, values.size, flush=True)
    for name, value in (
        ("predictions", np.stack(results, axis=1)),
        ("losses", losses),
        ("weights", weights),
    ):
        np.save(out / (name + ".npy"), np.asarray(value), allow_pickle=False)


def evaluate(folder, out):
    truth, choices, losses, weights = (
        np.load(folder / (k + ".npy"), allow_pickle=False)
        for k in ("targets", "predictions", "losses", "weights")
    )
    c.check(
        choices.shape == (6, 4, N, T)
        and truth.shape == choices.shape[1:]
        and losses.shape == (4, N, 4)
        and weights.shape == (4, N, 3),
        "bad results",
    )
    success = choices == truth
    changes = np.diff(truth.astype(int), axis=-1, prepend=0) != 0
    draws = np.random.default_rng(9532).integers(N, size=(2000, N))
    summary = {}
    for i, name in enumerate(MODES):
        s = success[i]
        summary[name] = dict(
            overall=regime.describe(s, changes),
            rates=s.mean(axis=(1, 2)).tolist(),
            advantage_of_adaptive=shift.paired(success[3], s, draws),
        )
        print(name, round(s.mean(), 6), *[round(x, 4) for x in summary[name]["rates"]], flush=True)
    excess = losses[:, :, -1] - losses[:, :, :3].min(axis=-1)
    files.write(
        out,
        dict(
            n=int(truth.size),
            hazards=HAZARD,
            scores=summary,
            mean_final=weights.mean(axis=1).tolist(),
            loss_per_step=(losses.mean(axis=(0, 1)) / T).tolist(),
            max_excess=float(excess.max()),
            mean_excess=float(excess.mean()),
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
