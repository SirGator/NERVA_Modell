"""Equal weight per complete initialization. No resampling of individual views or worlds."""

import json
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import confirm, survey
from .measures import average, pairs
from .trials import read


@lru_cache(maxsize=3)
def weights(size):
    if size < 2:
        raise ValueError("at least two full starts needed for an interval")
    draws = np.random.default_rng(20261230).integers(size, size=(99999, size))
    frequencies = np.zeros_like(draws)
    np.add.at(frequencies, (np.arange(len(draws))[:, None], draws), 1)
    return frequencies / float(size)


def estimate(values, coverage=0.95):
    v = np.asarray(values, dtype=float)
    if not 0 < coverage < 1 or v.ndim != 1 or not np.isfinite(v).all():
        raise ValueError("invalid observations or coverage")
    alpha = (1 - coverage) * 0.5
    bounds = np.quantile(weights(len(v)) @ v, [alpha, 1 - alpha])
    return {
        "n": len(v),
        "mean": float(v.mean()),
        "interval": bounds.tolist(),
        "coverage": coverage,
        "positive": int(sum(v > 1e-10)),
        "negative": int(sum(v < -1e-10)),
    }


def diff(left, right, key):
    if left.keys() != right.keys():
        raise ValueError("unmatched start families")
    return [left[s][key] - right[s][key] for s in sorted(left)]


def compare(left, right, primary=False):
    return {
        k: estimate(diff(left, right, k), 0.975 if primary and k == "kept" else 0.95)
        for k in (
            "kept",
            "acquire",
            "lost",
            "gained",
            "known",
            "old",
            "new",
            "both",
            "accuracy",
            "full",
            "silent",
            "tie",
            "spikes",
            "late",
        )
    }


def decision(result, minimum=0.05):
    low, high = result["kept"]["interval"]
    new_low = result["new"]["interval"][0]
    early_low = result["acquire"]["interval"][0]
    if low > minimum and min(new_low, early_low) > -minimum:
        return "useful"
    if high < -minimum:
        return "harm"
    if low > -minimum and high < minimum:
        return "within_bounds"
    return "unresolved"


def report(panel):
    if set(panel) != {p + k for p in ("", "frozen-") for k in confirm.SELECTED}:
        raise ValueError("missing conditions")
    for name, q in panel.items():
        if sorted(q) != confirm.SEEDS:
            raise ValueError("unexpected starts")
        if name.startswith("frozen-") and any(r["both"] != 0 for r in q.values()):
            raise ValueError("a frozen control passed a switch")
    primary = {k: compare(panel[a], panel[b], True) for k, (a, b) in confirm.PRIMARY.items()}
    secondary = {k: compare(panel[a], panel[b]) for k, (a, b) in confirm.SECONDARY.items()}
    interaction = {}
    for key in ("kept", "new", "both"):
        split = diff(panel["h4-layers"], panel["h4b3"], key)
        flat = diff(panel["h1-layers"], panel["h1b0"], key)
        interaction[key] = estimate([x - y for x, y in zip(split, flat, strict=True)])
    return {
        "means": {k: average(v) for k, v in panel.items()},
        "primary": primary,
        "decisions": {k: decision(x) for k, x in primary.items()},
        "secondary": secondary,
        "interaction": interaction,
        "starts": panel,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    args = p.parse_args()
    data = read(args.archive)
    survey.audit(data, confirm.SEEDS, confirm.cases())
    print(json.dumps(report(pairs(data)), allow_nan=False))
