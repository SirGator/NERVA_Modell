"""Train only on the short sequences. All arithmetic after fitting is integer."""

import argparse
import json
from pathlib import Path
import numpy as np
from .stimuli import ALPHABET, read, require, target, write

MODES = ("linear", "root", "triple", "eighth", "quarter")
SOURCES = ("population", "receptors")
SILENCE = 29
CAPACITY = 8


def traces(path):
    with path.open() as f:
        for line in f:
            yield json.loads(line)


def signals(path):
    pairs = []
    for row in traces(path):
        pair = []
        for key in SOURCES:
            pair.append(np.sum([b[key] for b in row["bins"]], axis=0, dtype=np.int64))
        pairs.append(pair)
    return np.stack(pairs)


def features(raw, n, source, mode):
    if source == "population":
        num, den = raw * 256, 4 * n
    else:
        require(source == "receptors", "unknown input")
        num, den = raw, 4
    if mode == "linear":
        z = num * 256 // den
    elif mode == "root":
        z = np.sqrt(num * 65536 // den).astype(np.int64)
    elif mode == "triple":
        z = num * 768 // den
    else:
        require(mode in ("eighth", "quarter"), "unknown map")
        z = (num * (8 if mode == "eighth" else 4) >= den) * 256
    result = np.minimum(z, 256)
    return np.pad(result, ((0, 0), (1, 0)), constant_values=256)


def learn(x, y, alpha, prior=None):
    # The first column is a constant with no penalty.
    n, d = x.shape
    x = x.astype(np.float64) / 256
    y = np.eye(len(ALPHABET))[y]
    if prior is None:
        p = np.eye(d) / alpha
        v = x[0, 1:]
        p[0, 0] = 1 + (v @ v) / alpha
        p[0, 1:] = p[1:, 0] = -v / alpha
        w = np.zeros((d, len(ALPHABET)))
        w[0] = y[0]
        start = 1
    else:
        w, p = (value.copy() for value in prior)
        require(w.shape == (d, len(ALPHABET)) and p.shape == (d, d), "inconsistent prior")
        start = 0
    for i in range(start, n):
        u = p @ x[i]
        denom = 1 + u @ x[i]
        require(denom >= 1, "bad covariance")
        w += np.outer(u, (y[i] - x[i] @ w) / denom)
        p -= np.outer(u, u) / denom
    return w, p


def quantize(w):
    d = w.shape[0]
    scale = min(65536.0, (65535 - d) / abs(w).sum(axis=0).max())
    weights = np.rint(w.T * scale).astype(np.int64)
    require(abs(weights).sum(axis=1).max() <= 65535, "current budget")
    return weights, scale


def compare(w, x, y, alpha):
    d = x.shape[1]
    x = x.astype(np.float64) / 256
    y = np.eye(len(ALPHABET))[y]
    penalty = alpha * np.eye(d)
    penalty[0, 0] = 0
    check = np.linalg.solve(x.T @ x + penalty, x.T @ y)
    error = float(abs(w - check).max())
    require(error < 1e-8, "bad recursive fit")
    return error


def fit(x, y, alpha):
    w, _ = learn(x, y, alpha)
    error = compare(w, x, y, alpha)
    weights, scale = quantize(w)
    return weights, scale, error


def winner(row):
    i = int(np.argmax(row))
    return i if np.count_nonzero(row == row[i]) == 1 else SILENCE


def classify(raw, n, source, model):
    key = SOURCES.index(source)
    x = features(raw[:, key], n, source, model["curve"])
    return x @ np.array(model["weights"], dtype=np.int64).T


def teaching(potentials, tasks):
    # Each demonstration contains exactly two slots. The teacher pulse only
    # tells us the first output, or silence. The observed cue supplies its row.
    matrix = np.zeros((3, 3), dtype=np.int64)
    for task in tasks:
        first = task["start"]
        hint = winner(potentials[task["cue"]])
        if not 26 <= hint < 29:
            continue
        answer = target(task)
        if not answer:
            matrix[hint - 26, 2] += 1
            continue
        a, b = [winner(row) for row in potentials[first : first + 2]]
        expected = ALPHABET.index(answer[0])
        if a < 26 and b < 26 and a != b and expected in (a, b):
            matrix[hint - 26, int(b == expected)] += 1
    return matrix.tolist()


def train(folder, out):
    inputs = {}
    for part in ("fit", "tune", "teach"):
        spec = read(folder / part / "plan.json")
        raw = signals(folder / part / "observed.jsonl")
        require(
            spec["n"] == 100000 and raw.shape == (len(spec["frames"]), 2, 256), "bad training data"
        )
        labels = np.array([ALPHABET.index(r[0]) for r in spec["frames"]])
        inputs[part] = (raw, labels, spec)
    raw, y, _ = inputs["fit"]
    dev, expected, _ = inputs["tune"]
    teaching_set, _, demo = inputs["teach"]
    chosen = {}
    report = {}
    for j, key in enumerate(SOURCES):
        best = -1
        curves = []
        for mode in MODES:
            x = features(raw[:, j], 100000, key, mode)
            test = features(dev[:, j], 100000, key, mode)
            for alpha in (1.0, 10.0, 100.0):
                weights, scale, error = fit(x, y, alpha)
                predictions = np.array([winner(row) for row in test @ weights.T])
                correct = int(np.count_nonzero(predictions == expected))
                curves.append(
                    dict(curve=mode, alpha=alpha, scale=scale, error=error, correct=correct)
                )
                if correct > best:
                    best = correct
                    chosen[key] = dict(curve=mode, weights=weights.tolist())
        report[key] = curves
        model = chosen[key]
        demo_scores = classify(teaching_set, 100000, key, model)
        model["routes"] = teaching(demo_scores, demo["tasks"])
        print(key, model["curve"], best, len(expected), model["routes"], flush=True)
    write(out / "curves.json", report)
    write(out / "policy.json", dict(version=1, **chosen))


def decay(scores):
    return np.sign(scores) * (abs(scores) * 63 // 64)


class Register:
    """Independent model of the gated order circuit. Kept blind to episode boundaries."""

    def __init__(self, routes, erase=False, swap=False):
        self.routes = np.asarray(routes, dtype=np.int64)
        if swap:
            self.routes = self.routes[:, [1, 0, 2]]
        self.erase = erase
        self.slots = []
        self.direction = None

    def step(self, signal):
        self.slots = [decay(row) for row in self.slots]
        event = winner(signal)
        output = None
        if self.direction is not None:
            current = self.slots.pop(0 if self.direction == 0 else -1)
            choice = winner(current)
            if choice < 26:
                output = choice
            if not self.slots:
                self.direction = None
        elif event < 26:
            self.slots.append(signal[:26].copy())
            self.slots = self.slots[-CAPACITY:]
        elif event == SILENCE:
            if self.erase:
                self.slots = []
        else:
            route = winner(self.routes[event - 26])
            if route >= 2:
                self.slots = []
            elif self.slots:
                self.direction = route
        return dict(event=event, output=output, stored=len(self.slots), direction=self.direction)


def simulate(raw, n, policy):
    result = {}
    for name in SOURCES:
        model = policy[name]
        pots = classify(raw, n, name, model)
        for tag, options in ((name, {}), ("erase", dict(erase=True)), ("swap", dict(swap=True))):
            if name == "receptors" and tag != name:
                continue
            reg = Register(model["routes"], **options)
            result[tag] = [reg.step(signal) for signal in pots]
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    train(**vars(p.parse_args()))
