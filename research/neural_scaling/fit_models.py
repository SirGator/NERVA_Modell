"""E06 performance surfaces. Fit only the crossed screen, before E12."""

import argparse
from itertools import product
from pathlib import Path

import numpy as np

from .metrics import read
from .runner import digest, save

EVAL = {
    "middle": (2, 768, 16, {}),
    "large": (2, 3072, 16, {}),
    "time": (2, 512, 24, {}),
    "small": (2, 512, 16, {}),
    "double": (2, 1024, 16, {}),
    "raster": (3, 768, 16, {}),
    "layout": (2, 768, 16, {"layout": "Branches"}),
    "lag": (2, 768, 16, {"delay": 1000}),
}
TERMS = ["1", "p", "N", "d", "p²", "N²", "d²", "p*N", "N*d", "p*d"]
RATE = ("bin4", "bin1", "silent", "saturated", "early_A", "final_B")
TARGETS = RATE + ("late90_us", "wall_us", "cpu_us", "peak_kib", "different_codes")


def crossed(rows, measure):
    seeds, sources = [sorted({r[k] for r in rows}) for k in ("seed", "family")]
    lookup = {(r["seed"], r["family"]): r for r in rows}
    if len(lookup) != len(rows) or len(rows) != len(seeds) * len(sources):
        raise ValueError("unbalanced sampling units")
    return np.array([[measure(lookup[s, f]) for f in sources] for s in seeds], dtype=float)


def indices(shape, repeats, seed=7406):
    rng = np.random.default_rng(seed)
    return (rng.integers(n, size=(repeats, n)) for n in shape[:2])


def interval(matrix):
    a, b = indices(matrix.shape, 4000)
    means = matrix[a[:, :, None], b[:, None, :]].mean(axis=(1, 2))
    return [float(matrix.mean()), *np.quantile(means, [0.025, 0.975]).tolist()]


def design(points):
    p, n, d = np.log2(np.array(points, dtype=float) / [2, 512, 16]).T
    return np.column_stack((p * 0 + 1, p, n, d, p * p, n * n, d * d, p * n, n * d, p * d))


def predict(x, coef, rate):
    z = x @ coef
    return 1 / (1 + np.exp(-np.clip(z, -32, 32))) if rate else z


def fit(x, y, rate):
    penalty = np.eye(x.shape[1]) * 0.1
    penalty[0, 0] = 0
    if not rate:
        return np.linalg.solve(x.T @ x + penalty, x.T @ y)
    coef = np.zeros(x.shape[1])
    for _ in range(60):
        prob = predict(x, coef, True)
        fisher = (x.T * (prob * (1 - prob))) @ x
        change = np.linalg.solve(fisher + penalty, x.T @ (y - prob) - penalty @ coef)
        coef += change
        if np.max(abs(change)) < 1e-8:
            break
    return coef


def surface(x, y, query, rate):
    def cv(k):
        errors = []
        for n in np.unique(x[:, 2]):
            mask = x[:, 2] != n
            est = fit(x[mask, :k], y[mask], rate)
            errors.extend((predict(x[~mask, :k], est, rate) - y[~mask]) ** 2)
        return float(np.mean(errors))

    scores = {i: cv(i) for i in (1, 4, 10)}
    k = min(scores, key=scores.get)
    coef = fit(x[:, :k], y, rate)
    residual = y - predict(x[:, :k], coef, rate)
    return {
        "cv_mse": scores,
        "terms": TERMS[:k],
        "coefficients": coef.tolist(),
        "predictions": dict(zip(EVAL, predict(query[:, :k], coef, rate).tolist())),
        "residual_by_logN": {str(n): float(residual[x[:, 2] == n].mean()) for n in np.unique(x[:, 2])},
        "rmse": float(np.sqrt((residual**2).mean())),
        "link": "logit" if rate else "identity",
    }


def calibration(root):
    rows = read(root / "matrix/scores.csv")
    points = list(product((1, 2, 4), (256, 512, 1024, 2048), (8, 16, 24)))
    x = design(points)
    test = design([pt[:3] for pt in EVAL.values()])
    if len(rows) != 432 or {r["family"] for r in rows} != {"21", "22"}:
        raise ValueError("unexpected calibration cohort")
    output = {
        "calibration": digest([r["output_sha"] for r in rows]),
        "grid": EVAL,
        "retention": "undefined when acquisition is zero",
        "models": {},
    }
    for key in TARGETS:

        def value(r, key=key):
            return float(r[key]) / (
                2 if key in ("early_A", "final_B") else int(r["queries"]) if key in RATE else 1
            )

        raw = np.array(
            [crossed([r for r in rows if r["group"] == f"p{p}n{n}d{d}"], value) for p, n, d in points]
        )
        if np.ptp(raw) == 0:
            output["models"][key] = {
                "constant": float(raw.min()),
                "predictions": {g: float(raw.min()) for g in EVAL},
            }
            continue
        model = surface(x, raw.mean((1, 2)), test, key in RATE)
        k = len(model["terms"])
        a, b = indices(raw.shape[1:], 500)
        coefs = np.array(
            [fit(x[:, :k], raw[:, i][:, :, j].mean((1, 2)), key in RATE) for i, j in zip(a, b)]
        )
        model["coef_ci"] = np.quantile(coefs, [0.025, 0.975], axis=0).T.tolist()
        pred = predict(test[:, :k], coefs.T, key in RATE)
        model["mean_ci"] = dict(zip(EVAL, np.quantile(pred, [0.025, 0.975], axis=1).T.tolist()))
        output["models"][key] = model
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    path = args.folder / "forecasts.json"
    if path.exists() or (args.folder / "confirm").exists():
        parser.error("forecast already locked")
    result = calibration(args.folder)
    save(path, result)
    print(result["models"]["bin4"]["predictions"])
