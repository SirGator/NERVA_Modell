"""Additional controls for sensory access and directed degree in EFR-01."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix

from .analysis import partition, contrast, fit, lesions, margins, check, match, REPS
from .report import load, paired
from .trial import SIZES, SEEDS, MODES, WIDTH, read, unpack, receptors, ensure, dump


def swap(edges, seed):
    rng = np.random.default_rng(seed)
    n, k = edges.shape
    shuffled = edges.copy()
    for _ in range(4):
        for slot in range(1, k):
            a, b = rng.permutation(n)[: 2 * (n // 2)].reshape(2, -1)
            x, y = shuffled[a, slot], shuffled[b, slot]
            ok = (
                (x != b)
                & (y != a)
                & (~(shuffled[a] == y[:, None]).any(axis=1))
                & (~(shuffled[b] == x[:, None]).any(axis=1))
            )
            shuffled[a[ok], slot] = y[ok]
            shuffled[b[ok], slot] = x[ok]
    ensure(np.array_equal(np.sort(edges, axis=0), np.sort(shuffled, axis=0)), "source change")
    return shuffled


def twins(group, ids, degree):
    outside = defaultdict(list)
    for i in np.flatnonzero(~group):
        outside[ids[i]].append(i)
    inside = []
    control = []
    for i in np.flatnonzero(group):
        candidates = outside[ids[i]]
        if candidates:
            j = min(candidates, key=lambda j: abs(degree[i] - degree[j]))
            inside.append(i)
            control.append(j)
            candidates.remove(j)
    return np.array(inside, dtype=int), np.array(control, dtype=int)


def examine(folder, n, seed, selected):
    d = read(folder / f"{seed}_{n}.gz")
    first, second = receptors(seed, n)
    ids = np.minimum(first, second) * 256 + np.maximum(first, second)
    inputs = [unpack(a) for a in d["inputs"]]
    keys = np.asarray(d["keys"]["transfer"]) // 4
    ref = np.asarray(d["keys"]["reference"]) // 4
    pre = inputs[3]
    rows = []
    for record, expected in zip(d["graphs"], selected, strict=True):
        edges = np.array(record["inputs"], dtype=np.int32)
        threshold = np.array(record["thresholds"])[:, None]
        replies = list(map(unpack, record["replies"]))
        adj = check(edges, threshold, inputs, replies)
        degrees = adj.sum(axis=0).A1.astype(int)
        features = np.column_stack((replies[1].sum(axis=1), degrees)).astype(float)
        groups, _ = partition(edges, seed + n)
        weights = fit(replies[0], ref)
        counts = adj @ pre

        def cut(ix):
            return margins(weights, counts - adj[:, ix] @ pre[ix] >= threshold, keys)

        details = []
        for item in expected["lesions"]:
            mask = groups == item["group"]
            f = item["family"]
            a, b = twins(mask, ids, degrees)
            ensure(
                mask.sum() == item["size"] and np.array_equal(pre[a], pre[b]), "mismatched access"
            )
            hit = cut(a)
            comparison = cut(b)
            delta = (comparison > 0).astype(float) - (hit > 0)
            rng = np.random.default_rng(seed + 11 * n + f)
            controls = (
                np.stack([cut(match(a, features, rng, excluded=mask)) for _ in range(REPS)])
                if len(a)
                else hit[None, :]
            )
            details.append(
                dict(
                    family=f,
                    count=len(a),
                    size=int(mask.sum()),
                    effect=contrast(delta, keys == f),
                    margin=contrast(comparison - hit, keys == f),
                    partial=contrast((controls > 0).mean(axis=0) - (hit > 0), keys == f),
                    partial_margin=contrast(controls.mean(axis=0) - hit, keys == f),
                    degree_gap=float(np.abs(degrees[a] - degrees[b]).sum()),
                )
            )
        perm = swap(edges, seed + 7 * n)
        alternate = csr_matrix(
            (np.ones(n * WIDTH, dtype=np.uint8), perm.ravel(), np.arange(n + 1) * WIDTH),
            shape=(n, n),
        )
        new = [alternate @ x >= threshold for x in inputs]
        check(perm, threshold, inputs, new)
        w = fit(new[0], ref)
        effect = lesions(
            groups,
            np.random.default_rng(seed + 3 * n),
            alternate,
            threshold,
            pre,
            replies[1],
            np.asarray(d["keys"]["calibration"]) // 4,
            new[3],
            keys,
            w,
            fit(inputs[0], ref),
        )
        for a, b in zip(effect, expected["lesions"], strict=True):
            ensure(
                all(
                    a[k] == b[k]
                    for k in (
                        "group",
                        "family",
                        "size",
                        "degree_gap",
                        "activity_gap",
                        "first_effect",
                    )
                ),
                "different controls",
            )
        matched = sum(t["count"] for t in details)
        size = sum(t["size"] for t in details)
        rows.append(
            dict(
                mode=record["name"],
                n=n,
                seed=seed,
                details=details,
                matched=matched,
                size=size,
                fraction=matched / max(size, 1),
                degree_gap=sum(t["degree_gap"] for t in details) / max(matched, 1),
                matched_effect=sum(t["effect"] for t in details) / 4,
                matched_margin=sum(t["margin"] for t in details) / 4,
                partial=sum(t["partial"] for t in details) / 4,
                partial_margin=sum(t["partial_margin"] for t in details) / 4,
                transfer=expected["transfer"],
                shuffled_transfer=float((margins(w, new[3], keys) > 0).mean()),
                original=expected["effect"],
                redirected=sum(t["effect"] for t in effect) / 4,
            )
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("raw", "scores", "out"):
        parser.add_argument(k, type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=3)
    args = parser.parse_args()
    selected = load(args.scores, False)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = [
            pool.submit(examine, args.raw, n, s, [selected[s, n, m] for m in MODES])
            for n, s in product(SIZES, SEEDS)
        ]
        rows = [row for job in jobs for row in job.result()]
    results = {}
    for m in MODES:

        def avg(k):
            return np.array(
                [np.mean([r[k] for r in rows if r["mode"] == m and r["seed"] == s]) for s in SEEDS]
            )

        results[m] = {
            k: paired(avg(k))
            for k in (
                "matched_effect",
                "matched_margin",
                "partial",
                "partial_margin",
                "redirected",
                "shuffled_transfer",
            )
        }
        results[m]["gain"] = paired(avg("transfer") - avg("shuffled_transfer"))
        results[m]["specific"] = paired(avg("original") - avg("redirected"))
    with (args.out / "inputs.json").open("xb") as file:
        file.write(dump(dict(rows=rows, results=results)))


if __name__ == "__main__":
    main()
