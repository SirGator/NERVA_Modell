"""Intervene on what was sent, conserving each chosen contact's spike count."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import numpy as np
from regionalization.analysis import partition
from regionalization.trial import dump, ensure, read
from .replay import matrix, topology, decode, gate, NTRAIN, replay_one, xgrid
from .trial import MODES, SEEDS, SIZES, CHANNELS, receptors, WIDTH

DRAWS = 4


def pick(inside, rng):
    count = inside.sum(axis=1, keepdims=True)
    total = np.minimum(count, inside.shape[1] - count)

    def draw(mask):
        order = (rng.random(inside.shape) + (~mask)).argsort(axis=1).argsort(axis=1)
        return order < total

    same, cross = draw(inside), draw(~inside)
    ensure(
        not np.any(same & cross) and np.all(same <= inside) and np.all(cross <= ~inside), "roles"
    )
    ensure(np.array_equal(same.sum(axis=1), cross.sum(axis=1)), "degree mismatch")
    return same, cross


def rename_within(groups, ids, rng):
    # Shuffle community labels only between copies of an identical receptor.
    cells = ids.argsort(kind="stable").reshape(CHANNELS, -1)
    other = groups.copy()
    other[cells] = groups[rng.permuted(cells, axis=1)]
    return other


def groupings(edges, seed):
    n = len(edges)
    groups, mod = partition(edges, seed + n)
    return {
        "graph": groups,
        "permuted": np.random.default_rng(seed + 41 * n).permutation(groups),
        "receptor": rename_within(groups, receptors(seed, n), np.random.default_rng(seed + 47 * n)),
    }, mod


def interventions(edges, adj, threshold, data, main, seed):
    n = len(edges)
    rows = data["quarter"]
    flip = data["flip"]
    x = data["x"][:, NTRAIN + rows]
    q = data["q"][:, NTRAIN + rows]
    y = data["truth"][rows]
    w = main["weights"]
    ensure(np.all(y != y[flip]) and np.array_equal(q, q[:, flip]), "counterfactual mismatch")
    first = adj @ x
    h = (first >= threshold).astype(np.int8)
    last = adj @ h

    def output(curr):
        ensure(curr.min() >= 0 and curr.max() <= WIDTH, "bad counterfactual current")
        return gate(curr, q, threshold, "coincide").T @ w

    normal = output(last)
    ensure(np.array_equal(normal, main["scores"]), "intact responses")
    all_swapped = output(last[:, flip])
    ensure(np.array_equal(all_swapped, normal[flip]), "reversal")
    labels, mod = groupings(edges, seed)
    groups = labels["graph"]
    quantities = dict(
        modularity=mod,
        groups=len(np.unique(groups)),
        full_swap=decode(all_swapped, y)["hits"],
        full_swap_changed=decode(all_swapped, y[flip])["hits"],
    )
    xdiff = x[:, flip] - x
    hdiff = h[:, flip] - h
    ensure(not xdiff.sum(axis=1).any() and not hdiff.sum(axis=1).any(), "marginal changed")
    early_dose = np.abs(xdiff).sum(axis=1)
    late_dose = np.abs(hdiff).sum(axis=1)
    details = []
    for name, g in labels.items():
        rng = np.random.default_rng(seed + 53 * n)
        inside = g[edges] == g[:, None]
        for draw in range(DRAWS):
            record = dict(
                grouping=name,
                draw=draw,
                inside=float(inside.mean()),
                agreement=float((g == groups).mean()),
            )
            for tag, mask in zip(("inner", "outer"), pick(inside, rng), strict=True):
                selected = matrix(edges, mask)
                event = first + selected @ xdiff
                ensure(event.min() >= 0 and event.max() <= WIDTH, "bad intermediate current")
                event = (event >= threshold).astype(np.int8)
                for when, z, dose in [
                    ("early", output(adj @ event), early_dose),
                    ("late", output(last + selected @ hdiff), late_dose),
                ]:
                    result = decode(z, y)
                    result["changed"] = int(dose[edges[mask]].sum())
                    result["alternative"] = decode(z, y[flip])["hits"]
                    record[when + "_" + tag] = result
                record["contacts"] = int(mask.sum())
            details.append(record)
    return dict(**quantities, details=details)


def score(job):
    folder, n, seed = job
    doc = read(folder / f"{seed}_{n}.gz")
    ensure(
        (doc["n"], doc["seed"]) == (n, seed) and [r["name"] for r in doc["graphs"]] == list(MODES),
        "run identity",
    )
    data = xgrid(doc)
    rows = []
    for r in doc["graphs"]:
        baselines, main = replay_one(r, data, doc)
        effects = interventions(*topology(r, n, seed), data, main, seed)
        rows.append(
            dict(
                mode=r["name"],
                n=n,
                seed=seed,
                baselines=baselines,
                base=main["baseline"],
                scores=main["scores"],
                key=data["truth"][data["quarter"]].tolist(),
                **effects,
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
            for group in pool.map(score, ((args.raw, n, s) for n, s in product(SIZES, SEEDS)))
            for r in group
        ]
    with (args.out / "recall.json").open("xb") as file:
        file.write(dump(rows))


if __name__ == "__main__":
    main()
