"""Audit calibration, delayed outputs and exact state recurrence."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import numpy as np
from regionalization.trial import dump, ensure, read, unpack
from .trial import SIZES, MODES, world, receptors, pack
from .calibrate import DELAYS, LAYOUTS, SEEDS, permutation
from .replay import NTRAIN, xgrid, topology, winner, gate, decode


def local_rule(adj, prior, stimuli):
    currents = adj @ stimuli
    true = stimuli.astype(bool)
    # Error and robustness objectives are recomputed here with scalar current counts.
    best_cost = None
    for level in range(2, 9):
        mistakes = np.sum((currents >= level) != true, axis=1)
        unsafe = np.sum(np.where(true, currents <= level, currents >= level - 1), axis=1)
        loss = 4 * mistakes + unsafe
        rank = loss * 64 + 8 * np.abs(prior[:, 0].astype(int) - level) + level
        if best_cost is None:
            best_cost = rank
            best = np.full(len(rank), level, dtype=np.int8)
        else:
            good = rank < best_cost
            best[good] = level
            best_cost = np.minimum(best_cost, rank)
    return best[:, None]


def verify(scores, replies):
    actual = np.vstack([unpack(row).T for row in replies])
    ensure(np.array_equal(winner(scores)[:, None] == np.arange(4), actual), "prediction mismatch")


def certificate(path, edges, t, h, q, y, weights):
    # One row per neuron. All 128 held-out trials at the end of the silent interval.
    state = pack(h.T).T
    cue = pack(q.T).T
    ensure(state.shape == cue.shape == (len(edges), 2), "certificate layout")
    for words, spikes in ((state, h), (cue, q)):
        ensure(
            np.array_equal(np.hstack([unpack(col) for col in words.T]), spikes), "certificate data"
        )
    ensure(np.array_equal(weights, weights.astype(int)), "nonintegral contact count")
    with path.open("x") as f:
        print(len(edges), *y, file=f)
        for i, sources in enumerate(edges):
            print(t[i, 0], *sources, *state[i], *cue[i], *weights[i].astype(int), file=f)


def inspect(folder, out, seed, n):
    doc = read(folder / f"{seed}_{n}.gz")
    ensure(
        (doc["n"], doc["seed"]) == (n, seed) and [r["name"] for r in doc["graphs"]] == list(MODES),
        "run identity",
    )
    data = xgrid(doc)
    y = data["truth"]
    ix = data["quarter"]
    calibration = world(seed)[0].T[receptors(seed, n)].astype(np.int8)
    raw = {(a["name"], a["layout"], a["delay"]): a for a in doc["answers"]}
    ensure(len(raw) == len(doc["answers"]) == len(MODES) * len(LAYOUTS) * len(DELAYS), "wrong grid")
    rows = []
    for graph in doc["graphs"]:
        m = graph["name"]
        edges, adj, prior = topology(graph, n, seed)
        fitted = local_rule(adj, prior, calibration)
        ensure(np.array_equal(fitted[:, 0], graph["local"]), "calibration discrepancy")
        levels = dict(
            original=prior,
            constant=np.full_like(prior, 4),
            local=fitted,
            permuted=fitted[permutation(seed, n)],
        )
        for tag, t in levels.items():
            h = data["x"]
            for d in range(1, max(DELAYS) + 1):
                h = (adj @ h >= t).astype(np.int8)
                if d not in DELAYS:
                    continue
                currents = adj @ h
                next_h = currents >= t
                fixed = np.all(next_h[:, NTRAIN + ix] == h[:, NTRAIN + ix], axis=0)
                response = gate(currents, data["q"], t, "coincide")
                packet = raw[m, tag, d]
                ensure(packet["drive"] == "coincide", "wrong final drive")
                weights = response[:, :NTRAIN] @ data["teach"][0]
                full = response[:, :NTRAIN] @ data["teach"][1]
                if d == 1:
                    early = weights
                out_spikes = response[:, NTRAIN:].T
                scores = out_spikes @ weights
                transfer = out_spikes @ early
                verify(scores, [row[0] for row in packet["replies"]])
                verify(out_spikes @ full, [row[1] for row in packet["replies"]])
                verify(transfer, packet["transfer"])
                correct = winner(scores[ix]) == y[ix]
                both = correct & fixed
                stats = decode(scores[ix], y[ix])
                general = decode(transfer[ix], y[ix])
                rows.append(
                    dict(
                        mode=m,
                        seed=seed,
                        n=n,
                        layout=tag,
                        delay=d,
                        threshold=float(t.mean()),
                        changed=float((t != prior).mean()),
                        persistent=int(fixed.sum()),
                        persistent_hits=int(both.sum()),
                        persistent_quartets=int(both.reshape(-1, 4).all(axis=1).sum()),
                        transfer=general["hits"],
                        transfer_quartets=general["quartets"],
                        active=float(h[:, NTRAIN + ix].mean()),
                        distinct=int(
                            np.any(
                                h[:, NTRAIN + ix] != h[:, NTRAIN + ix[data["flip"]]], axis=0
                            ).sum()
                        ),
                        all_hits=int((winner(scores) == y).sum()),
                        **stats,
                    )
                )
                if d == 16 and n == 4096 and seed == 28031 and tag in ("original", "local"):
                    certificate(
                        out / f"state_{m}_{tag}.txt",
                        edges,
                        t,
                        h[:, NTRAIN + ix],
                        data["q"][:, NTRAIN + ix],
                        y[ix],
                        weights,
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
        jobs = [pool.submit(inspect, args.raw, args.out, s, n) for n, s in product(SIZES, SEEDS)]
        rows = [r for job in jobs for r in job.result()]
    with (args.out / "long.json").open("xb") as file:
        file.write(dump(rows))


if __name__ == "__main__":
    main()
