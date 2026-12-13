"""Blinded graph discovery, frozen readouts and selective interventions in EFR-01."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product, combinations
from pathlib import Path
import random

import igraph as ig
import numpy as np
from scipy.sparse import csr_matrix

from .trial import BLOCKS, MODES, SEEDS, SIZES, TAGS, WIDTH, dump, ensure, read, sensory, unpack

REPS = 4


def rates(out, labels, classes=4):
    membership = np.eye(classes, dtype=np.float32)[labels]
    ensure(np.all(membership.sum(axis=0) > 0), "missing prototype")
    return out @ (membership / membership.sum(axis=0))


def fit(out, labels, classes=4):
    w = rates(out, labels, classes)
    return w - w.mean(axis=1, keepdims=True)


def margins(w, out, labels):
    """Minimum correct value minus maximum incorrect value. Exact binary fractions here."""
    scores = out.T @ w
    correct = np.zeros_like(scores, dtype=bool)
    correct[np.arange(len(scores))[:, None], labels.reshape(len(scores), -1)] = True
    targets = np.min(np.where(correct, scores, np.inf), axis=1)
    others = np.max(np.where(correct, -np.inf, scores), axis=1)
    return (targets - others) / len(w)


def partition(edges, seed):
    n, k = edges.shape
    ig.set_random_number_generator(random.Random(seed))
    pairs = np.stack([np.repeat(np.arange(n), k), edges.ravel()], axis=1)
    graph = ig.Graph(n=n, edges=pairs, directed=False)
    groups = graph.community_leiden(objective_function="modularity", resolution=1, n_iterations=4)
    return np.array(groups.membership), float(groups.modularity)


def match(ids, features, rng, excluded=None):
    n = len(features)
    available = np.ones(n, dtype=bool)
    available[ids] = False
    if excluded is not None:
        available[excluded] = False
    vals, inv = np.unique(features, axis=0, return_inverse=True)
    order = rng.permutation(np.flatnonzero(available))
    keys = inv[order]
    bins = np.split(
        order[np.argsort(keys, kind="stable")], np.bincount(keys, minlength=len(vals)).cumsum()[:-1]
    )
    counts = np.bincount(inv[ids], minlength=len(vals))
    scale = np.maximum(1e-8, features.std(axis=0))
    left = np.array([len(row) for row in bins])
    result = []
    for z in np.argsort(-counts, kind="stable"):
        need = counts[z]
        if need == 0:
            break
        dist = np.square((vals - vals[z]) / scale).sum(axis=1)
        for a in np.argsort(dist, kind="stable"):
            take = min(need, left[a])
            if take:
                left[a] -= take
                result.append(bins[a][left[a] : left[a] + take])
                need -= take
            if need == 0:
                break
        ensure(need == 0, "matching failed")
    return np.concatenate(result)


def preference(groups, calibration):
    counts = np.bincount(groups)
    total = np.zeros((len(counts), 4))
    np.add.at(total, groups, calibration)
    means = total / counts[:, None]
    top = means.max(axis=1, keepdims=True)
    unique = (means == top).sum(axis=1) == 1
    best = {}
    for g in np.flatnonzero(unique & (counts <= len(groups) // 2)):
        f = int(means[g].argmax())
        gap = (4 * means[g, f] - means[g].sum()) / 3
        score = gap * np.sqrt(counts[g])
        if score > best.get(f, (0,))[0]:
            best[f] = (float(score), int(g))
    return {f: g for f, (_, g) in best.items()}


def contrast(v, mask):
    return float(v[mask].mean() - v[~mask].mean())


def dissociations(details, field):
    results = {r["family"]: r[field] for r in details}
    return sum(
        int(results[i][i] > results[i][j] and results[j][j] > results[j][i])
        for i, j in combinations(sorted(results), 2)
    )


def lesions(groups, rng, adj, threshold, pre, cal, cal_keys, out, keys, w, direct):
    features = np.column_stack((cal.sum(axis=1), adj.sum(axis=0).A1)).astype(float)
    pref = preference(groups, rates(cal, cal_keys))
    base = margins(w, out, keys)
    current = adj @ pre

    def silenced(ids):
        remaining = current - adj[:, ids] @ pre[ids]
        return margins(w, remaining >= threshold, keys)

    details = []
    for family, group in sorted(pref.items()):
        selected = np.flatnonzero(groups == group)
        hit = silenced(selected)
        controls = [match(selected, features, rng) for _ in range(REPS)]
        control = np.stack([silenced(ids) for ids in controls])
        balance = features[selected].mean(axis=0) - features[np.concatenate(controls)].mean(axis=0)
        diff = (control > 0).mean(axis=0) - (hit > 0)
        target = keys == family

        def by_family(d):
            return [float(d[keys == f].mean()) for f in range(4)]

        def downstream(weights, spikes):
            def drop(ids):
                cut = weights.copy()
                cut[ids] = 0
                return margins(cut, spikes, keys) > 0

            return np.mean([drop(ids) for ids in controls], axis=0) - drop(selected)

        input_only = downstream(direct, pre)
        output_only = downstream(w, out)
        details.append(
            dict(
                transmission=by_family(diff),
                first=by_family(input_only),
                second=by_family(output_only),
                first_effect=contrast(input_only, target),
                second_effect=contrast(output_only, target),
                family=family,
                group=group,
                size=len(selected),
                activity_gap=float(balance[0]),
                degree_gap=float(balance[1]),
                target_loss=float(((base > 0).astype(float) - (hit > 0))[target].mean()),
                control_loss=float(((base > 0) - (control > 0).mean(axis=0))[target].mean()),
                target=float(diff[target].mean()),
                other=float(diff[~target].mean()),
                effect=contrast(diff, target),
                margin_effect=contrast(control.mean(axis=0) - hit, target),
                preference=contrast(out[selected].mean(axis=0), target),
            )
        )
    return details


def cooperation(edges, groups, rng, threshold, pre, keys, w):
    inner = groups[edges] == groups[:, None]
    n, width = inner.shape

    def cut(keep):
        adj = csr_matrix(
            (keep.ravel().astype(np.uint8), edges.ravel(), np.arange(n + 1) * width), shape=(n, n)
        )
        return margins(w, (adj @ pre) >= threshold, keys)

    m = cut(inner)
    counts = inner.sum(axis=1, keepdims=True)
    null = np.stack(
        [cut(rng.random(edges.shape).argsort(axis=1).argsort(axis=1) < counts) for _ in range(REPS)]
    )
    return dict(
        internal=float(inner.mean()),
        cut=float((m > 0).mean()),
        random_cut=float((null > 0).mean()),
        interaction=float((null > 0).mean() - (m > 0).mean()),
        interaction_margin=float(null.mean() - m.mean()),
    )


def check(edges, threshold, stimuli, response):
    n, width = edges.shape
    ensure(width == WIDTH and np.all((0 <= edges) & (edges < n)), "budget")
    ensure(np.array_equal(edges[:, 0], (np.arange(n) - 1) % n), "cycle")
    ensure(not np.any(edges == np.arange(n)[:, None]), "self")
    ensure(np.all(np.diff(np.sort(edges), axis=1) > 0), "duplicate")
    ensure(threshold.shape == (n, 1) and np.all((2 <= threshold) & (threshold <= 8)), "threshold")
    adj = csr_matrix(
        (np.ones(n * width, dtype=np.uint8), edges.ravel(), np.arange(n + 1) * width), shape=(n, n)
    )
    for pre, post in zip(stimuli, response, strict=True):
        ensure(np.array_equal(adj @ pre >= threshold, post), "volley mismatch")
    return adj


def evaluate(doc, r, stimuli, keys, start):
    seed, n = doc["seed"], doc["n"]
    name = r["name"]
    ensure(r["seed"] == seed and len(r["history"]) == BLOCKS, "history")
    edges = np.array(r["inputs"], dtype=np.int32)
    threshold = np.array(r["thresholds"])[:, None]
    replies = list(map(unpack, r["replies"]))
    adj = check(edges, threshold, stimuli, replies)
    ref, cal, old, new, pair = replies
    labels, cal_keys, old_keys, new_keys, pair_keys = keys
    w = fit(ref, labels // 4)
    m_old = margins(fit(ref, labels, 16), old, old_keys)
    m_new = margins(w, new, new_keys // 4)
    m_joint = margins(w, pair, pair_keys)
    groups, q = partition(edges, seed + n)
    counts = np.bincount(groups)
    replaced = sum(int(np.sum(~np.any(edges == start[:, j, None], axis=1))) for j in range(WIDTH))
    row = dict(
        n=n,
        seed=seed,
        mode=name,
        groups=len(counts),
        largest=float(counts.max() / n),
        modularity=q,
        changed=replaced / (n * WIDTH),
        activity=float(new.mean()),
        silent=float((new.sum(axis=1) == 0).mean()),
        turnover=sum(t[0] for t in r["history"]) / (n * BLOCKS),
        threshold=float(threshold.mean()),
        field=float(np.mean(r["field"])),
    )
    for key, m in zip(("retention", "transfer", "pairs"), (m_old, m_new, m_joint), strict=True):
        row[key] = float((m > 0).mean())
        row[key + "_margin"] = float(m.mean())
    perm = np.random.default_rng(seed + 2 * n).permutation(groups)
    direct = fit(stimuli[0], labels // 4)
    row["direct"] = float((margins(direct, stimuli[3], new_keys // 4) > 0).mean())
    row["independent"] = doc.get("independent", False)
    for prefix, g in [("", groups), ("null_", perm)]:
        rng = np.random.default_rng(seed + 3 * n)
        details = lesions(
            g, rng, adj, threshold, stimuli[3], cal, cal_keys // 4, new, new_keys // 4, w, direct
        )
        row[prefix + "lesions"] = details
        row[prefix + "chosen"] = len(details)
        for field in ("transmission", "first", "second"):
            row[prefix + field + "_pairs"] = dissociations(details, field)
        for field in (
            "effect",
            "preference",
            "margin_effect",
            "target",
            "other",
            "first_effect",
            "second_effect",
        ):
            row[prefix + field] = sum(t[field] for t in details) / 4
        coop = cooperation(
            edges, g, np.random.default_rng(seed + 4 * n), threshold, stimuli[4], pair_keys, w
        )
        row.update({prefix + k: v for k, v in coop.items()})
    return row


def analyze(task):
    path, n, seed = task
    d = read(path / f"{seed}_{n}.gz")
    ensure(
        d["n"] == n and d["seed"] == seed and [r["name"] for r in d["graphs"]] == list(MODES),
        "identity",
    )
    histories, keys = sensory(seed, n)
    ensure(d["inputs"] == histories[BLOCKS:].tolist() and d["keys"] == keys, "sensory mismatch")
    stimuli = list(map(unpack, d["inputs"]))
    labels = [np.asarray(keys[t]) for t in TAGS]
    start = np.array(d["graphs"][0]["inputs"], dtype=np.int32)
    result = [evaluate(d, r, stimuli, labels, start) for r in d["graphs"]]
    print(n, seed, flush=True)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("data", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, choices=range(1, 9), default=3)
    args = p.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = [
            r
            for result in pool.map(analyze, ((args.data, n, s) for n, s in product(SIZES, SEEDS)))
            for r in result
        ]
    with (args.out / "scores.json").open("xb") as file:
        file.write(dump(rows))


if __name__ == "__main__":
    main()
