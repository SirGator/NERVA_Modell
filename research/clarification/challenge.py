"""Calibrate on validation, then hold fixed while replacing the second signal."""

import argparse
from pathlib import Path
import numpy as np
from allocation.corpus import partition
from capability_lab.experiment import read, save, signature, check
from corroboration.evaluate import write, read as load
from .sources import view
from .policy import mix, choose, order, scores
from .alignment import shifted, nearest, learn, score, RULES
from .crossfit import probe
from .assessment import measure, audit


def matched(early, later, y, selected, keep):
    n = sum(keep)
    accepted = [i for i, k in zip(selected, keep, strict=True) if k]
    count = measure(early, later, y, accepted)[0]
    count.update(asked=len(selected), accepted=n, rejected=len(selected) - n)
    return count


def signals(binary, network, a, b, x, z, selected, weight, start):
    orders = [list(range(len(b))), shifted(a, 13003), nearest(b)]
    orders.extend(shifted(a, seed) for seed in range(start, start + 32))
    indices = [(i, p[i]) for p in orders for i in selected]
    values = score(binary, network, a, b, x, z, indices)
    count = len(selected)
    later = []
    for p in orders:
        r = [None] * len(b)
        for i in selected:
            r[i] = choose(mix(x[i], z[p[i]], weight))
        later.append(r)
    return dict(
        selected=selected,
        first=[choose(v) for v in x],
        later=later,
        affinities={
            m: [v[i : i + count] for i in range(0, len(v), count)] for m, v in values.items()
        },
        order=signature(orders),
        keys=[q.key for q in a],
    )


def report(raw, limits, y):
    results = {}
    for m in RULES:
        rows = [
            matched(raw["first"], later, y, raw["selected"], [v >= limits[m] for v in values])
            for values, later in zip(raw["affinities"][m], raw["later"], strict=True)
        ]
        stats = {
            k: [float(np.mean(values)), min(values), max(values)]
            for k in ("correct", "accepted", "net", "loss", "gain")
            for values in [[r[k] for r in rows[3:]]]
        }
        results[m] = dict(
            genuine=rows[0],
            swapped=rows[1],
            similar=rows[2],
            random=stats,
            utility=0.8 * rows[0]["correct"] + 0.2 * stats["correct"][0],
        )
    return results


def develop(binary, data, source, base, training, out):
    net = learn(binary, view(source, "train", "first"), view(source, "train", "second"))
    model = read(base / "best.json.gz")
    gate = read(training / "gate.json.gz")
    check(gate["chosen"] == "margin", "different policy selected")
    a, b = view(source, "validation", "first"), view(source, "validation", "second")
    x, z = probe(binary, model, a), probe(binary, model, b)
    rows = scores(binary, gate, a, x, set(model["vocabulary"]))
    selected = sorted(order(rows, "margin")[: len(rows) * 20 // 100])
    raw = signals(binary, net, a, b, x, z, selected, gate["weight"], 13051)
    limits = {m: float(np.quantile(raw["affinities"][m][0], 0.05)) for m in RULES}
    _, _, truth = partition(data, "validation", True)
    result = report(raw, limits, [truth[q.key] for q in a])
    winner = max(RULES, key=lambda m: result[m]["utility"])
    net.update(limits=limits, chosen=winner, gate=signature(gate))
    save(out / "contacts.json.gz", net)
    write(
        out / "development.json",
        dict(
            limits=limits,
            results=result,
            chosen=winner,
            config=signature(net),
            edges=[len(net[k]) for k in ("bind", "scramble")],
            vocab=len(net["vocab"]),
        ),
    )
    print(winner, limits)
    print({k: round(r["utility"], 3) for k, r in result.items()})


def blind(binary, source, first, later, trained, out):
    records = read(first / "first.json.gz")
    future = read(later / "later.json.gz")
    audit(source, records, future)
    net = read(trained / "contacts.json.gz")
    check(
        net["gate"] == records["config"]
        and signature(net) == load(trained / "development.json")["config"],
        "changed detector",
    )
    a, b = view(source, "test", "first"), view(source, "test", "second")
    ids = records["actions"]["margin-20"]
    raw = signals(
        binary, net, a, b, records["values"], future["values"], ids, records["weight"], 13011
    )
    check(
        all(
            raw["later"][j][i] == future[k][i]
            for j, k in enumerate(("choices", "swapped"))
            for i in ids
        ),
        "unprotected decisions changed",
    )
    raw.update(config=signature(net))
    save(out / "interventions.json.gz", raw)
    print("sealed", len(ids), signature(raw))


def assess(data, trained, tests, out):
    raw = read(tests / "interventions.json.gz")
    cfg = load(trained / "development.json")
    check(cfg["config"] == raw["config"], "configuration changed")
    _, _, truth = partition(data, "test", True)
    metrics = report(raw, cfg["limits"], [truth[k] for k in raw["keys"]])
    write(out / "alignment.json", dict(chosen=cfg["chosen"], results=metrics))
    for k, m in metrics.items():
        print(
            k,
            m["genuine"]["correct"],
            m["swapped"]["correct"],
            m["similar"]["correct"],
            m["random"]["correct"],
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    steps = p.add_subparsers(dest="action", required=True)
    for act, args in {
        "develop": "binary data source base training out",
        "blind": "binary source first later trained out",
        "assess": "data trained tests out",
    }.items():
        sub = steps.add_parser(act)
        for name in args.split():
            sub.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    {"develop": develop, "blind": blind, "assess": assess}[opt.pop("action")](**opt)
