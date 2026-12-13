"""One-pass recursive least squares and conversion to a bounded NERVA readout."""

import argparse
from pathlib import Path
import numpy as np
from document_memory import corpus as files
from passage_memory import corpus as c
from . import care, fit, infer, native


class Recursive:
    def __init__(self, alpha):
        c.check(np.isfinite(alpha) and alpha > 0, "invalid regularisation")
        self.alpha = alpha
        self.w = None
        self.p = None

    def add(self, x, y):
        c.check(
            x.ndim == 1 and x[0] == 1 and np.isfinite(x).all() and y in (-1, 1), "invalid sample"
        )
        if self.w is None:
            v = x[1:]
            self.w = np.zeros_like(x, dtype=np.float64)
            self.w[0] = y
            self.p = np.eye(len(x)) / self.alpha
            self.p[0, 0] = 1 + (v @ v) / self.alpha
            self.p[0, 1:] = self.p[1:, 0] = -v / self.alpha
            return
        u = self.p @ x
        d = 1 + x @ u
        c.check(np.isfinite(d) and d >= 1, "invalid recursive denominator")
        self.w += u * ((y - self.w @ x) / d)
        self.p -= np.outer(u, u) / d

    def freeze(self):
        scale = min(4096.0, (65535 - len(self.w)) / max(float(abs(self.w).sum()), 1.0))
        weights = np.rint(self.w * scale).astype(np.int64)
        c.check(
            abs(weights).sum() <= 65535 and np.max(abs(weights - self.w * scale)) <= 0.5,
            "bad rounding",
        )
        return dict(scale=scale, weights=weights.tolist())


def verify(x, y, alpha):
    # Re-solving the normal equations is an audit only. Neither those
    # coefficients nor the held-out decisions are used to update the readout.
    forward, reverse = Recursive(alpha), Recursive(alpha)
    checkpoints = []
    for i, (row, target) in enumerate(zip(x, y, strict=True), start=1):
        forward.add(row, target)
        reverse.add(x[-i], y[-i])
        if i not in (1, 16, 64, 256, len(y)):
            continue
        a = x[:i].T @ x[:i] + alpha * np.diag([0] + [1] * (x.shape[1] - 1))
        b = x[:i].T @ y[:i]
        error = float(abs(forward.w - np.linalg.solve(a, b)).max())
        residual = float(abs(a @ forward.p - np.eye(len(a))).max())
        c.check(max(error, residual) < 1e-8, "incorrect recursion")
        checkpoints.append(dict(n=i, weight_error=error, inverse_error=residual))
    c.check(
        abs(forward.w - reverse.w).max() < 1e-8
        and forward.freeze()["weights"] == reverse.freeze()["weights"],
        "order dependence",
    )
    return forward, checkpoints


def train(study, out):
    d = study / "data"
    train, dev = [files.read(study / "gate" / (s + ".json"))["events"] for s in ("fit", "dev")]
    fit_labels, gold = [files.read(d / (s + "-labels.json")) for s in ("fit", "dev")]
    sample = fit.training(train, fit_labels)
    x = np.asarray(sample["inputs"], dtype=np.float64) / 256
    y = 2 * np.asarray(sample["targets"], dtype=np.float64) - 1
    binary = study / "model/edit_read"
    curves = []
    for alpha in (0.01, 0.1, 1.0, 10.0):
        model, checks = verify(x, y, alpha)
        cell = model.freeze()
        values = native.score(binary, [e["x"] for e in dev], cell["weights"])
        rows = [dict(e, learned=v) for e, v in zip(dev, values, strict=True)]
        curves.append(dict(alpha=alpha, checks=checks, **cell, **fit.select(rows, gold, "learned")))
    chosen = max(curves, key=lambda row: row["utility"])
    gate = files.read(study / "model/gate.json")
    gate["rules"]["learned"] = {k: v for k, v in chosen.items() if k != "checks"}
    files.write(out / "checks.json", curves)
    files.write(out / "gate.json", gate)
    care.calibrate(binary, out / "gate.json", d, study / "gate/dev.json", out / "care.json")
    print("selected", chosen["alpha"], chosen["utility"], flush=True)


def predict(study, out):
    bank = files.read(study / "blind/large.json")
    rows = infer.infer(study / "model/edit_read", out / "model/gate.json", bank)
    files.write(out / "predictions.json", [row["choices"]["learned"] for row in rows])


def evaluate(study, control, out):
    from . import evaluate as metrics

    predicted = files.read(out / "predictions.json")
    prior = files.read(control)
    labels = files.read(study / "data/test-labels.json")
    inputs = files.read(study / "data/test-inputs.json")
    rows = list(zip(predicted, prior, labels, inputs["queries"], strict=True))
    groups = [None] * len(inputs["lessons"])
    for value, prev, (idx, kind), key in rows:
        if kind == "unrelated":
            groups[idx] = key
        if kind in ("same", "self"):
            c.check(value == idx, "lost literal answer")
    c.check(None not in groups, "incomplete grouping")
    scores = {}
    for mode in ("learned", "ridge", "online"):
        cases = {}
        differences = 0
        for value, prev, (idx, kind), _ in rows:
            if kind not in metrics.TRANSFER:
                continue
            chosen = value if mode == "online" else prev[mode]
            differences += int(chosen != value)
            cases[idx, kind] = chosen == idx if kind == "changed" else chosen is None
        utility, dist = metrics.summary(groups, cases)
        if mode == "learned":
            baseline = dist
        counts = [
            sum(int(v) for (_, kind), v in cases.items() if kind == k) for k in metrics.TRANSFER
        ]
        scores[mode] = dict(
            utility=utility,
            counts=counts,
            different_from_online=differences,
            vs_original=metrics.interval(dist - baseline),
        )
        print(mode, utility, counts, differences, flush=True)
    files.write(out / "report.json", scores)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for fn, fields in (
        (train, "study out"),
        (predict, "study out"),
        (evaluate, "study control out"),
    ):
        s = subs.add_parser(fn.__name__)
        for field in fields.split():
            s.add_argument(field, type=Path)
    opt = vars(p.parse_args())
    {f.__name__: f for f in (train, predict, evaluate)}[opt.pop("action")](**opt)
