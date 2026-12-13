"""Measure partition stability and frozen readouts after an independent world shift."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from pathlib import Path
import subprocess
import numpy as np
from .analysis import fit, margins, partition, check
from .report import paired
from .trial import BLOCKS, WIDTH, MODES, TAGS, dump, ensure, sensory, unpack

SIZES = (1024, 4096, 16384)
SEEDS = range(25031, 25039)


def ari(left, right):
    """ARI from pair counts, independent of names of groups."""

    def pairs(ids):
        sizes = np.unique(ids, return_counts=True)[1]
        return int((sizes * (sizes - 1)).sum()) // 2

    n = len(left)
    total = n * (n - 1) // 2
    a, b = pairs(left), pairs(right)
    ab = pairs(left * n + right)
    den = (a + b) * total - 2 * a * b
    return 2 * (ab * total - a * b) / den if den else 1.0


def snapshot(binary, seed, training, test, protection):
    request = dict(
        protection=protection,
        seed=seed,
        width=WIDTH,
        learning=len(training),
        windows=np.concatenate([training, test]).tolist(),
    )
    raw = subprocess.run([binary], input=dump(request), stdout=subprocess.PIPE, check=True)
    records = [json.loads(line) for line in raw.stdout.splitlines()]
    ensure([r["name"] for r in records] == list("DEF" if protection else MODES), "missing arm")
    return records


def measure(r, reference, n, seed, test, labels):
    def structure(graph):
        edges = np.asarray(graph["inputs"], dtype=np.int32)
        groups, _ = partition(edges, seed + n)
        return edges, groups

    edges, groups = structure(r)
    old, previous = structure(reference)
    current = list(map(unpack, r["replies"]))
    before = list(map(unpack, reference["replies"]))
    check(edges, np.array(r["thresholds"])[:, None], test, current)
    ensure(r["history"][:BLOCKS] == reference["history"], "diverging prefix")
    retained = sum(np.any(edges == old[:, j, None], axis=1).sum() for j in range(WIDTH))
    row = dict(
        mode=r["name"],
        seed=seed,
        n=n,
        ari=ari(groups, previous),
        same_edges=float(retained / (WIDTH * n)),
        groups=len(np.unique(groups)),
    )
    for i, world in enumerate(("old", "new")):
        offset = i * len(TAGS)
        target = labels[i]
        for tag, k, classes in (("transfer", 3, 4), ("retention", 2, 16)):
            labels_ref = np.array(target["reference"]) // (16 // classes)
            truth = np.array(target[tag]) // (16 // classes)

            def score(spikes):
                return float(
                    (
                        margins(fit(spikes, labels_ref, classes), current[offset + k], truth) > 0
                    ).mean()
                )

            row[f"{world}_{tag}"] = score(before[offset])
            row[f"{world}_{tag}_refit"] = score(current[offset])
    row["minimum"] = min(row["old_transfer"], row["new_transfer"])
    return row


def compare_worlds(binary, n, seed, protection):
    fixed, old = sensory(seed, n, 2 * BLOCKS)
    fresh, new = sensory(seed, n, BLOCKS, seed + 50000)
    tests = np.concatenate((fixed[2 * BLOCKS :], fresh[BLOCKS:]))
    cases = {
        "before": fixed[:BLOCKS],
        "same": fixed[: 2 * BLOCKS],
        "switch": np.concatenate((fixed[:BLOCKS], fresh[:BLOCKS])),
    }
    base = snapshot(binary, seed, cases["before"], tests, protection)
    inputs = list(map(unpack, tests))
    rows = []
    for arm, train in cases.items():
        state = base if arm == "before" else snapshot(binary, seed, train, tests, protection)
        ensure(
            protection
            or (
                state[0]["replies"] == base[0]["replies"]
                and state[0]["inputs"] == base[0]["inputs"]
            ),
            "baseline shift",
        )
        for r, b in zip(state, base, strict=True):
            rows.append(dict(condition=arm, **measure(r, b, n, seed, inputs, [old, new])))
    print(n, seed, flush=True)
    return rows


def summary(rows, starts, protection):
    results = {}
    modes = "DEF" if protection else MODES
    for mode, condition in product(modes, ("before", "same", "switch")):
        selected = [x for x in rows if x["mode"] == mode and x["condition"] == condition]
        results[mode + "_" + condition] = {
            k: float(np.mean([x[k] for x in selected]))
            for k in selected[0]
            if k not in ("seed", "mode", "n", "condition")
        }

    def seeds(m, c, k):
        return np.array(
            [
                np.mean(
                    [
                        x[k]
                        for x in rows
                        if x["seed"] == s and x["mode"] == m and x["condition"] == c
                    ]
                )
                for s in starts
            ]
        )

    stats = {}
    if protection:
        for m in "DF":
            for k in ("minimum", "old_transfer", "new_transfer", "old_retention", "new_retention"):
                stats[f"E_{m}_{k}"] = paired(seeds("E", "switch", k) - seeds(m, "switch", k))
    for m in modes:
        for c in ("same", "switch"):
            for k in ("old_transfer", "old_retention", "new_transfer"):
                stats[f"{m}_{c}_{k}"] = paired(seeds(m, c, k) - seeds(m, "before", k))
        for k in ("old_transfer", "ari", "same_edges", "old_retention", "new_transfer"):
            stats[f"{m}_difference_{k}"] = paired(seeds(m, "switch", k) - seeds(m, "same", k))
    return dict(means=results, contrasts=stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=3)
    parser.add_argument("--protection", action="store_true")
    args = parser.parse_args()
    starts = range(26031, 26039) if args.protection else SEEDS
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = [
            pool.submit(compare_worlds, args.binary.resolve(), n, seed, args.protection)
            for n, seed in product(SIZES, starts)
        ]
        rows = [row for job in jobs for row in job.result()]
    with (args.out / "stability.json").open("xb") as file:
        file.write(dump(dict(rows=rows, **summary(rows, starts, args.protection))))


if __name__ == "__main__":
    main()
