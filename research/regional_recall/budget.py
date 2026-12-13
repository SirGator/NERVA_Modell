"""Fresh test against target-wise degree- and protected-cycle-matched transmission."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from itertools import product
from pathlib import Path
import numpy as np
from regionalization.analysis import partition
from regionalization.trial import dump, ensure, read
from .trial import MODES, BUDGET, SIZES
from .replay import NTRAIN, topology, matrix, xgrid
from .long_delay import verify
from .paths import refit
from .report import contrast
from .intervene import DRAWS


def balanced(mask, rng):
    match = mask.copy()
    order = rng.random(mask[:, 1:].shape).argsort(axis=1).argsort(axis=1)
    match[:, 1:] = order < mask[:, 1:].sum(axis=1, keepdims=True)
    ensure(
        np.array_equal(match[:, 0], mask[:, 0])
        and np.array_equal(match.sum(axis=1), mask.sum(axis=1)),
        "budget mismatch",
    )
    return match


def run(item):
    raw, n, seed = item
    doc = read(raw / f"{seed}_{n}.gz")
    ensure(
        (doc["seed"], doc["n"]) == (seed, n) and [r["name"] for r in doc["graphs"]] == list(MODES),
        "run identity",
    )
    data = xgrid(doc)
    ix = NTRAIN + data["quarter"]
    rows = []
    for r in doc["graphs"]:
        m = r["name"]
        edges, _, t = topology(r, n, seed)
        groups, _ = partition(edges, seed + n)
        outer = groups[edges] != groups[:, None]
        rng = np.random.default_rng(seed + 65537 * n)
        conditions = [("full", 0, np.ones_like(outer)), ("outer", 0, outer)]
        conditions.extend(("random", i, balanced(outer, rng)) for i in range(DRAWS))
        for kind, draw, mask in conditions:
            adj = matrix(edges, mask)
            h = (adj @ data["x"] >= t).astype(np.int8)
            current = adj @ h
            response = (current > 0) & (data["q"] > 0)
            if kind == "full":
                (ref,) = (
                    z
                    for z in doc["answers"]
                    if z["name"] == m and z["delay"] == 1 and z["drive"] == "coincide"
                )
                w = response[:, :NTRAIN] @ data["teach"][0]
                verify(response[:, NTRAIN:].T @ w, [v[0] for v in ref["replies"]])
            hits = refit(data, current, None)
            rows.append(
                dict(
                    mode=m,
                    seed=seed,
                    n=n,
                    condition=kind,
                    draw=draw,
                    contacts=adj.nnz,
                    ring=int(mask[:, 0].sum()),
                    active=float(h[:, ix].mean()),
                    final=float(response[:, ix].mean()),
                    **hits,
                )
            )
    print(seed, n, flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=3)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = [
            r
            for group in pool.map(run, ((args.raw, n, s) for n, s in product(SIZES, BUDGET)))
            for r in group
        ]
    collapsed = []
    keys = ("perfect", "hits", "active", "final")
    for n, seed, m, tag in product(SIZES, BUDGET, MODES, ("full", "outer", "random")):
        subset = [
            r for r in rows if (r["n"], r["seed"], r["mode"], r["condition"]) == (n, seed, m, tag)
        ]
        ensure(
            [r["draw"] for r in subset] == list(range(DRAWS if tag == "random" else 1)),
            "missing condition",
        )
        means = {k: float(np.mean([r[k] for r in subset])) for k in keys}
        collapsed.append(dict(seed=seed, n=n, mode=m, condition=tag, **means))
    stats = {
        m + "_" + k: contrast(
            collapsed, k, BUDGET, dict(mode=m, condition="outer"), dict(mode=m, condition="random")
        )
        for m, k in product(MODES, keys)
    }
    with (args.out / "budget.csv").open("x", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (args.out / "budget_stats.json").open("xb") as file:
        file.write(dump(stats))


if __name__ == "__main__":
    main()
