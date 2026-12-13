"""Check the mixed-response identity and necessary crossing conditions by quartet."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from itertools import product
from pathlib import Path
import numpy as np
from regionalization.trial import read, ensure
from .trial import SIZES, SEEDS
from .replay import NTRAIN, topology, matrix, xgrid, winner
from .intervene import groupings


def path_counts(h, q, y, w, currents, inner, scores):
    # Rows are cells. Columns in each block are AB0, AB1, BA0, BA1.
    ensure(np.array_equal(h[:, ::2], h[:, 1::2]), "history depends on cue")
    ensure(
        np.array_equal(q.reshape(len(q), -1, 4)[:, :, :2], q.reshape(len(q), -1, 4)[:, :, 2:]),
        "cue depends on history",
    )
    a, b = y[::4], y[1::4]
    ensure(np.all(a != b) and np.array_equal(y[2::4], b) and np.array_equal(y[3::4], a), "targets")
    perfect = (winner(scores) == y).reshape(-1, 4).all(axis=1)
    cue = q[:, ::4] - q[:, 1::4]
    delta = (w[:, a] - w[:, b]) * cue

    def changes(c):
        return (c[:, ::4] > 0).astype(np.int8) - (c[:, 2::4] > 0)

    contribution = changes(currents) * delta
    margin = (
        scores.reshape(-1, 4, 4)[np.arange(len(a)), :, a]
        - scores.reshape(-1, 4, 4)[np.arange(len(b)), :, b]
    )
    cross = margin @ np.array([1, -1, -1, 1])
    ensure(np.array_equal(contribution.sum(axis=0), cross), "mixed identity")
    ensure(np.all(cross[perfect] >= 4), "perfect answers require contrast")
    sources = inner @ h
    outer = currents - sources

    def impossible(c):
        # If every potential feature has zero contrast, no choice of linear weights helps.
        return ~np.any(changes(c) * cue != 0, axis=0)

    def identical(graph):
        # LR-0070 crossing_needed uses the stronger per-contact hypothesis.
        changed = graph @ np.abs(h[:, ::4] - h[:, 2::4])
        return ~np.any((changed > 0) & (delta != 0), axis=0)

    no_internal = identical(inner)
    ensure(not np.any(impossible(currents) & perfect), "no mixed feature")
    ensure(
        not np.any(no_internal & perfect & ~np.any((changes(outer) * delta) != 0, axis=0)),
        "crossing witness absent",
    )
    return dict(
        perfect=int(perfect.sum()),
        crossing_lemma=int((perfect & no_internal).sum()),
        impossible_inner=int((perfect & impossible(sources)).sum()),
        impossible_outer=int((perfect & impossible(outer)).sum()),
        no_inner_feature=int(impossible(sources).sum()),
        no_outer_feature=int(impossible(outer).sum()),
    )


def refit(data, currents, original):
    """Relearn the same local readout with the reduction present in every example."""
    ix = NTRAIN + data["quarter"]
    response = (currents > 0) & (data["q"] > 0)
    weights = response[:, :NTRAIN].astype(np.int32) @ data["teach"][0].astype(np.int32)
    hits = winner(response[:, ix].T.astype(np.int32) @ weights) == data["truth"][data["quarter"]]
    solved = hits.reshape(-1, 4).all(axis=1)
    result = dict(hits=int(hits.sum()), perfect=int(solved.sum()))
    if original is not None:
        result["retained"] = int((solved & original).sum())
    return result


def inspect(job):
    raw, n, seed = job
    doc = read(raw / f"{seed}_{n}.gz")
    ensure((doc["seed"], doc["n"]) == (seed, n), "run identity")
    data = xgrid(doc)
    ix = data["quarter"]
    y = data["truth"][ix]
    rows = []
    for r in doc["graphs"]:
        edges, adj, t = topology(r, n, seed)
        labels, _ = groupings(edges, seed)
        h = (adj @ data["x"] >= t).astype(np.int8)
        currents = adj @ h
        response = (currents > 0) & (data["q"] > 0)
        w = response[:, :NTRAIN].astype(np.int32) @ data["teach"][0].astype(np.int32)
        s = response[:, NTRAIN + ix].T.astype(np.int32) @ w
        solved = (winner(s) == y).reshape(-1, 4).all(axis=1)
        for tag, g in labels.items():
            inside = g[edges] == g[:, None]
            inner = matrix(edges, inside)
            counts = path_counts(
                h[:, NTRAIN + ix],
                data["q"][:, NTRAIN + ix],
                y,
                w,
                currents[:, NTRAIN + ix],
                inner,
                s,
            )
            for kind, a in (("inner", inner), ("outer", matrix(edges, ~inside))):
                counts[f"{kind}_contacts"] = a.nnz
                isolated = (a @ data["x"] >= t).astype(np.int8)
                for stage, source in (("late", h), ("both", isolated)):
                    for k, v in refit(data, a @ source, solved).items():
                        counts[f"{kind}_{stage}_{k}"] = v
            rows.append(dict(mode=r["name"], n=n, seed=seed, grouping=tag, **counts))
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
            for group in pool.map(inspect, ((args.raw, n, s) for n, s in product(SIZES, SEEDS)))
            for r in group
        ]
    reference = read_summary(args.raw)
    ensure(len(rows) == 3 * len(reference) == 216, "incomplete panel")
    ensure(
        all(r["perfect"] == reference[r["seed"], r["n"], r["mode"]] for r in rows),
        "incorrect quartet total",
    )
    with (args.out / "paths.csv").open("x", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_summary(raw):
    return {
        (r["seed"], r["n"], r["mode"]): r["base"]["quartets"]
        for r in json.loads((raw / "recall.json").read_bytes())
    }


if __name__ == "__main__":
    main()
