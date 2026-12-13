"""Paired additional spikes on one sign or on the same number of distributed channels."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from itertools import product
from pathlib import Path
import numpy as np
from regionalization.trial import read, dump, ensure
from .trial import LEFT, SIZES, TRAIN, world, receptors
from .intervene import DRAWS
from .calibrate import DISTURBED
from .report import contrast
from .replay import NTRAIN, topology, winner, xgrid
from .disturbance import advance, first_step, summarize


def additions(state, candidates, ids, rng):
    # First axis is the three non-present signs. Their receptor sets are disjoint.
    ensure(np.array_equal(state[:, 0::2], state[:, 1::2]), "cue in state")
    offers = np.zeros_like(candidates[0])
    for pattern in candidates:
        for i, row in enumerate(pattern):
            offers[i, rng.choice(np.flatnonzero(row), 3, replace=False)] = 1
    ensure(np.all(offers.sum(axis=1) == 9), "overlapping signs")
    single, spread = state.copy(), state.copy()
    removed = 0
    for i, (a, b) in enumerate(zip(candidates[0], offers, strict=True)):
        inactive = state[:, 2 * i] == 0
        av = np.flatnonzero(inactive & (a[ids] != 0))
        bv = np.flatnonzero(inactive & (b[ids] != 0))
        k = min(len(av), len(bv))
        removed += abs(len(av) - len(bv)) * 2
        for z, pool in ((single, av), (spread, bv)):
            chosen = pool if len(pool) == k else rng.choice(pool, k, replace=False)
            z[chosen, 2 * i : 2 * i + 2] = 1
    ensure(np.array_equal(single.sum(axis=0), spread.sum(axis=0)), "dose")
    return dict(single=single, spread=spread), removed


def run(job):
    raw, n, seed = job
    doc = read(raw / f"{seed}_{n}.gz")
    ensure((doc["seed"], doc["n"]) == (seed, n), "run identity")
    data = xgrid(doc)
    ix = data["quarter"]
    y = data["truth"][ix]
    cue = data["q"][:, NTRAIN + ix]
    (graph,) = (r for r in doc["graphs"] if r["name"] == "B")
    _, adj, _ = topology(graph, n, seed)
    t = np.array(graph["local"], np.int8)[:, None]
    h, weights = first_step(data, adj, t, doc, "B", "local")
    source = advance(adj, t, h, 7, "normal")
    clean = advance(adj, t, source, 8, "normal")

    def output(z):
        return winner(((adj @ z > 0) & (cue > 0)).T @ weights)

    reference = output(clean)
    patterns = world(seed)[1][TRAIN:]
    ids = receptors(seed, n)
    examples = ix[::2]
    choices = [patterns[examples // 32, (LEFT[examples % 32] + k) % 4] for k in (1, 2, 3)]
    result = []
    rng = np.random.default_rng(seed + 2003 * n)
    for draw in range(DRAWS):
        pair, removed = additions(source, choices, ids, rng)
        for tag, z in pair.items():
            state = advance(adj, t, z, 8, "normal")
            pred = output(state)
            r = summarize(source, z, clean, state, y, pred, reference)
            hits = (pred == y).reshape(-1, 2)
            result.append(
                dict(
                    n=n,
                    seed=seed,
                    draw=draw,
                    stimulus=tag,
                    removed=removed,
                    left=int(hits[:, 0].sum()),
                    right=int(hits[:, 1].sum()),
                    **r,
                )
            )
        ensure(result[-1]["dose"] == result[-2]["dose"], "dose mismatch")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=3)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = [
            r
            for group in pool.map(run, ((args.raw, n, s) for n, s in product(SIZES, DISTURBED)))
            for r in group
        ]
    collapsed = []
    keys = ("hits", "left", "right", "recovery")
    for n, seed, tag in product(SIZES, DISTURBED, ("single", "spread")):
        subset = [r for r in rows if (r["n"], r["seed"], r["stimulus"]) == (n, seed, tag)]
        ensure([r["draw"] for r in subset] == list(range(DRAWS)), "missing comparison")
        means = {k: float(np.mean([r[k] for r in subset])) for k in keys}
        collapsed.append(dict(seed=seed, n=n, stimulus=tag, **means))
    stats = {
        k: contrast(collapsed, k, DISTURBED, dict(stimulus="spread"), dict(stimulus="single"))
        for k in keys
    }
    with (args.out / "matched.csv").open("x", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (args.out / "matched_stats.json").open("xb") as file:
        file.write(dump(stats))


if __name__ == "__main__":
    main()
