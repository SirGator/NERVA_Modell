"""State perturbations on the same frozen graph with the same one-step reader."""

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import numpy as np
from regionalization.trial import dump, ensure, read, unpack
from .trial import LEFT, MODES, SIZES, TRAIN, TEST, receptors, world
from .calibrate import DISTURBED
from .long_delay import verify
from .replay import NTRAIN, xgrid, topology, winner, gate
from .report import contrast

DYNAMICS = ("normal", "hold", "hysteresis")
SHOCKS = ("none", "swap5", "swap20", "distractor")


def advance(adj, t, h, k, rule):
    if rule == "hold":
        return h
    ensure(rule in ("hysteresis", "normal"), "unrecognized rule")
    for _ in range(k):
        threshold = t + 1 - 2 * h if rule == "hysteresis" else t
        z = (adj @ h >= threshold).astype(np.int8)
        if np.array_equal(z, h):
            break
        h = z
    return h


def shocks(h, distractor, seed):
    ensure(np.array_equal(h[:, ::2], h[:, 1::2]), "cue reached perturbation")
    rng = np.random.default_rng(seed)
    small = h.copy()
    big = h.copy()
    for j in range(0, h.shape[1], 2):
        on = np.flatnonzero(h[:, j])
        off = np.flatnonzero(h[:, j] == 0)
        size = min(len(on), len(off))
        for selection in (on, off):
            ids = rng.choice(selection, size=size // 5, replace=False)
            small[ids[: size // 20], j : j + 2] ^= 1
            big[ids, j : j + 2] ^= 1
    for z in (small, big):
        ensure(np.array_equal(h.sum(axis=0), z.sum(axis=0)), "population mismatch")
    return dict(none=h, swap5=small, swap20=big, distractor=h | distractor)


def summarize(base, h, clean, noisy, y, pred, reference):
    perturb = np.count_nonzero(base != h, axis=0)
    err = np.count_nonzero(clean != noisy, axis=0)
    dose = int(perturb.sum())
    hits = pred == y
    good = reference == y
    return dict(
        dose=dose,
        residual=int(err.sum()),
        recovery=1 - float(err.sum()) / dose if dose else 0.0,
        affected=int((perturb > 0).sum()),
        restored=int(((perturb > 0) & (err == 0)).sum()),
        hits=int(hits.sum()),
        quartets=int(hits.reshape(-1, 4).all(axis=1).sum()),
        won=int((hits & ~good).sum()),
        lost=int((~hits & good).sum()),
        tied=int((pred < 0).sum()),
    )


def first_step(data, adj, t, doc, m, tag):
    ix = data["quarter"]
    first = (adj @ data["x"] >= t).astype(np.int8)
    response = gate(adj @ first, data["q"], t, "coincide")
    weights = response[:, :NTRAIN] @ data["teach"][0]
    raw = [a for a in doc["answers"] if a["name"] == m and a["layout"] == tag and a["delay"] == 1]
    ensure(len(raw) == 1, "no original")
    verify(response[:, NTRAIN:].T @ weights, raw[0]["transfer"])
    return first[:, NTRAIN + ix], weights


def probe(job):
    folder, seed, n = job
    doc = read(folder / f"{seed}_{n}.gz")
    ensure((doc["n"], doc["seed"]) == (n, seed), "wrong study")
    data = xgrid(doc)
    rows = []
    ix = data["quarter"]
    y = data["truth"][ix]
    cue = data["q"][:, NTRAIN + ix]
    _, patterns, _ = world(seed)
    shift = (
        patterns[TRAIN:, (LEFT + 1) % 4]
        .reshape(32 * TEST, -1)[ix][:, receptors(seed, n)]
        .T.astype(np.int8)
    )
    for graph in doc["graphs"]:
        m = graph["name"]
        _, adj, prior = topology(graph, n, seed)
        for tag, t in (("local", np.array(graph["local"], np.int8)[:, None]), ("original", prior)):
            state, weights = first_step(data, adj, t, doc, m, tag)

            def output(x):
                return winner(gate(adj @ x, cue, t, "coincide").T @ weights)

            for method in DYNAMICS:
                source = advance(adj, t, state, 7, method)
                clean = advance(adj, t, source, 8, method)
                reference = output(clean)
                if method == "normal":
                    later = [
                        a
                        for a in doc["answers"]
                        if a["name"] == m and a["layout"] == tag and a["delay"] == 16
                    ]
                    given = np.vstack([unpack(z).T for z in later[0]["transfer"]])[ix]
                    ensure(
                        np.array_equal(reference[:, None] == np.arange(4), given),
                        "baseline transfer",
                    )
                for name, h in shocks(source, shift, seed + 7 * n).items():
                    noisy = clean if name == "none" else advance(adj, t, h, 8, method)
                    result = summarize(source, h, clean, noisy, y, output(noisy), reference)
                    if method == "hold":
                        ensure(result["residual"] == result["dose"], "copy changed itself")
                    rows.append(
                        dict(mode=m, seed=seed, n=n, layout=tag, rule=method, shock=name, **result)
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
            for group in pool.map(probe, ((args.raw, s, n) for s, n in product(DISTURBED, SIZES)))
            for r in group
        ]
    expected = set(product(DISTURBED, SIZES, MODES, ("original", "local"), DYNAMICS, SHOCKS))
    ids = {tuple(r[k] for k in ("seed", "n", "mode", "layout", "rule", "shock")) for r in rows}
    ensure(len(rows) == len(ids) and ids == expected, "incomplete perturbation grid")
    stats = {}
    for shock, k in product(SHOCKS, ("recovery", "hits", "quartets")):
        filt = dict(mode="B", layout="local", shock=shock)
        stats[shock + "_" + k] = contrast(
            rows, k, DISTURBED, dict(**filt, rule="normal"), dict(**filt, rule="hold")
        )
    with (args.out / "perturbations.csv").open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (args.out / "perturbations.json").open("xb") as file:
        file.write(dump(dict(rows=rows, stats=stats)))
    with (args.out / "perturbation_stats.json").open("xb") as file:
        file.write(dump(stats))


if __name__ == "__main__":
    main()
