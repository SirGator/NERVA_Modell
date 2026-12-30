"""Track exactly the same switches before learning B, after B and with local contacts muted."""

import json
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

from .estimates import estimate, weights
from .scores import choice
from .timing import DELAY, SEEDS
from .trials import read, targets, write

GROUPS = {
    "split": ("split", "reverse"),
    "mixed": ("interleaved", "inverted"),
    "uniform": ("uniform",),
}


def counts(trial):
    spec = trial["description"]
    first = spec["spec"]["first"]
    if spec["spec"]["intervention"]["practice"]:
        raise ValueError("the retrieval test requires unaltered practice")
    worlds = [record["response"]["series"] for record in trial["records"]]
    labels = [targets(spec["seed"], w) for w in range(4)]
    if len(worlds) != 4:
        raise ValueError("expected four target assignments")
    table = Counter()
    for q in range(12, 24):
        letter = q % 4
        if letter // 2 != first:
            continue
        for w in range(4):
            other = w ^ (1 << first)
            if other < w:
                continue

            def hit(at, field, w=w, other=other, q=q, letter=letter):
                def winner(i):
                    stage = worlds[i][at]
                    rows = stage["responses"] if field == "free" else stage["intervention"][field]
                    return choice(rows[q]) == labels[i][letter]

                return int(winner(w) and winner(other))

            acquired, available, muted = hit(1, "free"), hit(2, "free"), hit(2, "muted")
            if hit(0, "free") or hit(2, "release") != available:
                raise ValueError("starting signal or irreversible change")
            table[f"{acquired}{available}{muted}"] += 1
    return table


def ratio(a, b):
    if any(not 0 <= u <= v for u, v in zip(a, b, strict=True)):
        raise ValueError("invalid conditional rate")
    if not sum(b):
        return None
    samples = weights(len(b))
    numerator, denom = samples @ a, samples @ b
    mask = denom > 0
    return {
        "n": sum(b),
        "hits": sum(a),
        "mean": sum(a) / sum(b),
        "undefined": int(sum(~mask)),
        "interval": np.quantile(numerator[mask] / denom[mask], [0.025, 0.975]).tolist(),
    }


def totals(panel):
    def series(*keys):
        return [sum(r.get(k, 0) for k in keys) for r in panel]

    lost = series("100", "101")
    kept = series("110", "111")
    recovered = series("101")
    hurt = series("110")
    result = {k: sum(series(k)) for k in map("".join, product("01", repeat=3))}
    n = sum(result.values())
    if not n or any(sum(row.values()) * len(panel) != n for row in panel):
        raise ValueError("unbalanced panel")
    return {
        "counts": result,
        "n": n,
        "rescue": ratio(recovered, lost),
        "harm": ratio(hurt, kept),
        "retention": ratio(kept, series("100", "101", "110", "111")),
        "net": estimate([(r - h) * len(panel) / n for r, h in zip(recovered, hurt, strict=True)]),
        "starts": panel,
    }


def report(archive, reference):
    results = {}
    for trial in archive:
        row = trial["description"]
        train, t, order = row["name"].split("-")
        if train != "0":
            continue
        ident = (row["seed"], t, order)
        if ident in results or order != ("ab", "ba")[row["spec"]["first"]]:
            raise ValueError("duplicate or misordered case")
        results[ident] = counts(trial)
    if set(results) != set(product(SEEDS, DELAY, ("ab", "ba"))):
        raise ValueError("wrong retrieval cohort")
    for s, t in product(SEEDS, DELAY):
        row = results[s, t, "ab"] + results[s, t, "ba"]
        if sum(row.values()) != 24:
            raise ValueError("incomplete case table")
        for bit, phase, metric in [(0, "00", "acquire"), (1, "00", "old"), (2, "01", "old")]:
            x = sum(v for k, v in row.items() if k[bit] == "1")
            if abs(x / 24 - reference["starts"][str(s)][phase][t][metric]) > 1e-10:
                raise ValueError("different marginal rate")
    return {
        k: totals(
            [
                sum((results[s, t, o] for t, o in product(modes, ("ab", "ba"))), Counter())
                for s in SEEDS
            ]
        )
        for k, modes in GROUPS.items()
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("reference", type=Path)
    p.add_argument("result", type=Path)
    args = p.parse_args()
    out = report(read(args.archive), read(args.reference))
    write(args.result, out)
    for k, r in out.items():
        print(k, json.dumps({field: d for field, d in r.items() if field != "starts"}))
