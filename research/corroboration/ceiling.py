"""Exact attainable sign accuracy of an unrestricted sum of row and column scores."""

from fractions import Fraction
from itertools import permutations
from functools import lru_cache
from pathlib import Path
import argparse
import numpy as np
from capability_lab.choice import selection
from capability_lab.experiment import check
from .pressure import SEEDS, CAPACITY, curriculum, read
from .evaluate import write
from .rectangles import T


@lru_cache(maxsize=8)
def orders(n):
    check(1 <= n <= 8, "order too large")
    return np.array(list(permutations(range(n))), dtype=np.int16)


def optimal(y, mask):
    """Predictions before a cut are 0, after it 1. Skip unscored positions."""
    n, m = y.shape
    check(y.shape == mask.shape and bool(np.isin(y, [0, 1]).all()), "bad table")
    if not mask.any():
        return dict(hits=0, rank=list(range(n)), cuts=[0] * m)
    # Begin with all ones. Moving the cut down one row wins on a zero
    # and loses on a one. Keep the best prefix including the empty one.
    perm = orders(n)
    delta = np.where(mask, np.where(y, -1, 1), 0).astype(np.int16)
    prefix = np.zeros((len(perm), n + 1, m), dtype=np.int16)
    np.cumsum(delta[perm], axis=1, out=prefix[:, 1:, :], dtype=np.int16)
    gain = prefix.max(axis=1).sum(axis=1)
    winner = int(gain.argmax())
    rank = perm[winner].argsort()
    cuts = prefix[winner].argmax(axis=0)
    hits = int(gain[winner] + y[mask].sum())
    check(int(((rank[:, None] >= cuts) == y)[mask].sum()) == hits, "unattainable maximum")
    return dict(hits=hits, rank=rank.tolist(), cuts=cuts.tolist())


def evaluate(keys, y, rec):
    state = rec["states"][1]
    result = selection(rec["motor"][1])

    def low(k):
        a, b = state["volts"][k][:2]
        return Fraction(b) - Fraction(a)

    values = np.array([[low(k) for k in line] for line in keys], dtype=object)
    approx = values[:, :1] + values[:1, :] - values[0, 0]
    residual = max(abs(x) for x in (values - approx).flat)
    check(residual < T, "unsupported rounding error")
    mask = np.array([[not any(j >= 48 for j in state["active"][k]) for k in line] for line in keys])
    correct = result[keys] == y
    check(bool(np.all((approx * (2 * y - 1))[correct & mask] > 0)), "zero margin")
    best = optimal(y, mask)
    ceiling = best["hits"] + int((~mask).sum())
    check(int(correct.sum()) <= ceiling, "upper bound violated")
    return dict(
        max_error=float(residual), actual=int(correct.sum()), ceiling=ceiling, solution=best
    )


def run(root, out):
    evidence = []
    for seed in SEEDS:
        trial = read(root / "pressure" / f"{seed}.json.gz")
        order, lessons = curriculum(seed)
        check(trial["order"] == order and trial["lessons"] == lessons, "curriculum")
        bits = {k: v for k, (_, v) in zip(order, lessons, strict=True)}
        for p in (0, 1):
            keys = np.array([[16 * r + c for c in range(1 - p, 16, 2)] for r in range(p, 16, 2)])
            y = np.array([[bits[k] for k in row] for row in keys])
            results = {}
            for name in CAPACITY:
                a, b = (side[name] for side in trial["sides"])
                check(
                    all(
                        a["motor"][1][k] == b["motor"][1][k]
                        and all(
                            a["states"][1][s][k] == b["states"][1][s][k]
                            for s in ("active", "volts")
                        )
                        for k in keys.flat
                    ),
                    "unequal worlds",
                )
                results[name] = evaluate(keys, y, a)
            evidence.append(dict(seed=seed, parity=p, results=results))
    totals = {}
    for name in CAPACITY:
        data = [d["results"][name] for d in evidence]
        totals[name] = dict(
            max_error=max(t["max_error"] for t in data),
            ceiling=sum(t["ceiling"] for t in data),
            actual=sum(t["actual"] for t in data),
        )
    write(out / "orders.json", evidence)
    write(out / "ceiling.json", dict(samples=64 * len(evidence), scores=totals))
    print(totals)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    run(**vars(p.parse_args()))
