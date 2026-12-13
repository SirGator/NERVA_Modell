"""Fresh controlled changes. No hidden rates, truths or labels in the native readout."""

import argparse
from pathlib import Path
import numpy as np
from passage_memory import corpus as c
from document_memory import corpus as files
from . import change, native


STATIONARY = [(p, q) for p in (0.005, 0.065, 0.30) for q in (0.06, 0.28)]
AB = (0.008, 0.22), (0.30, 0.05)
MODES = ("joint", "equal", "single", "immediate", "adaptive2", "fixed2")


def prepare(lessons, out):
    values = [v for _, v in files.read(lessons)["lessons"]]
    n = len(values)
    c.check(n == 551, "wrong edit partition")
    pairs = [
        [a, next(values[(i + j) % n] for j in range(1, n) if values[(i + j) % n] != a)]
        for i, a in enumerate(values)
    ]
    files.write(out / "values.json", pairs)
    rng = np.random.default_rng(9411)
    events, targets = [], []
    for first, second in [(v, v) for v in STATIONARY] + [AB, AB[::-1]]:
        hazards, errors = np.repeat(np.asarray([first, second]).T, 64, axis=1)
        flips = rng.random((n, 128)) < hazards
        state = np.cumsum(flips, axis=1) % 2
        obs = state ^ (rng.random((n, 128)) < errors)
        events.append(np.pad(obs, ((0, 0), (1, 0))))
        targets.append(state)
    np.save(out / "streams.npy", np.array(events, dtype=np.uint8), allow_pickle=False)
    np.save(out / "targets.npy", np.array(targets, dtype=np.uint8), allow_pickle=False)


def check(streams, mode):
    """Independent vectorised comparison over hidden states and parameter hypotheses."""
    switches = np.repeat([1 / 128, 1 / 32, 1 / 8, 3 / 8], 5)
    noise = np.tile([0.0, 1 / 16, 1 / 8, 1 / 4, 3 / 8], 4)
    if mode == "single":
        switches = noise = np.asarray([0.125])
    a = np.full((len(streams), len(noise)), 1.0 / len(noise))
    b = np.zeros_like(a)
    chosen = np.zeros(len(a), dtype=int)
    history = []
    for event in streams[:, 1:].T:
        previous_a = (1 - switches) * a + switches * b
        previous_b = (1 - switches) * b + switches * a
        likelihood = np.where(event[:, None] == 0, 1 - noise, noise)
        a, b = previous_a * likelihood, previous_b * (1 - likelihood)
        z = (a + b) * len(noise) if mode == "equal" else (a + b).sum(axis=1, keepdims=True)
        a /= z
        b /= z
        diff = (b - a) * (2**20)
        value = (np.sign(diff) * np.floor(abs(diff) + 0.5)).sum(axis=1)
        chosen = np.where(value == 0, chosen, value > 0)
        history.append(chosen)
    return np.stack(history, axis=1)


def run(binary, trace, streams, out):
    events = np.load(streams, allow_pickle=False)
    c.check(
        events.shape == (8, 551, 129) and events.max() == 1 and not events[:, :, 0].any(),
        "wrong input",
    )
    laws = [change.LAWS[i] for i in [0, 1, 6]]
    rows = []
    for k, data in enumerate(events):
        args = data.tolist()
        base = native.request(binary, kind="replay", streams=args, laws=laws)
        new = native.request(trace, kind="replay", streams=args)
        result = np.asarray(new + base, dtype=np.uint8)
        c.check(result.shape == (6, 551, 128), "missing steps")
        for i, mode in enumerate(MODES[:3]):
            expected = check(data, mode)
            c.check(np.array_equal(result[i], expected), f"posterior inconsistency {mode} {k}")
        for i, law in enumerate(laws):
            other = change.reference(data[None], **law)[0]
            c.check(np.array_equal(result[i + 3], other), "threshold inconsistency")
        rows.append(result)
        print("verified", k, result.size, flush=True)
    np.save(out, np.stack(rows, axis=1), allow_pickle=False)


def describe(matrix, switch):
    return dict(
        accuracy=float(matrix.mean()),
        after_switch=float(matrix[switch].mean()),
        stable=float(matrix[~switch].mean()),
        switches=int(switch.sum()),
    )


def delta(diff):
    units = diff.mean(axis=(0, 2))
    rng = np.random.default_rng(9412)
    draws = rng.integers(len(units), size=(2000, len(units)))
    bounds = np.quantile(units[draws].mean(axis=1), [0.025, 0.975])
    return dict(difference=float(units.mean()), interval=bounds.tolist())


def evaluate(folder, answers, labels, out):
    choices = np.load(folder / "predictions.npy", allow_pickle=False)
    truth = np.load(folder / "targets.npy", allow_pickle=False)
    c.check(
        choices.shape == (6, 8, 551, 128) and truth.shape == choices.shape[1:],
        "bad prediction shape",
    )
    correct = choices == truth
    changes = np.diff(truth.astype(int), axis=-1, prepend=0) != 0
    recall = [
        (idx, p["choices"]["learned"])
        for (idx, role), p in zip(files.read(labels), files.read(answers), strict=True)
        if role == "changed"
    ]
    c.check(len(recall) == 413, "wrong linguistics set")
    active = [j for j, k in recall if j == k]
    table = {}
    for i, mode in enumerate(MODES):
        ok = correct[i]
        stat = describe(ok[:6], changes[:6])
        stat["combined_recall"] = float(ok[:6, active].sum() / (6 * len(recall) * 128))
        stat["trials"] = int(ok[:6].size)
        table[mode] = dict(
            stationary=stat,
            variable=describe(ok[6:], changes[6:]),
            conditions=[describe(data, switch) for data, switch in zip(ok, changes, strict=True)],
            vs_immediate=delta(ok[:6].astype(float) - correct[3, :6]),
            vs_equal=delta(ok[:6].astype(float) - correct[1, :6]),
        )
        print(
            mode,
            round(stat["accuracy"], 5),
            round(table[mode]["variable"]["accuracy"], 5),
            round(stat["combined_recall"], 5),
            flush=True,
        )
    files.write(out, dict(rates=STATIONARY, transitions=[AB, AB[::-1]], scores=table))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for action, fields in (
        ("prepare", ("lessons", "out")),
        ("run", ("binary", "trace", "streams", "out")),
        ("evaluate", ("folder", "answers", "labels", "out")),
    ):
        s = subs.add_parser(action)
        for field in fields:
            s.add_argument(field, type=Path)
    opt = vars(p.parse_args())
    fn = dict(prepare=prepare, run=run, evaluate=evaluate)[opt.pop("action")]
    fn(**opt)
