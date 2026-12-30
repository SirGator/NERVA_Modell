"""Independently join visual spikes to recorded fields and count every required reversal."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from statistics import mean

from .audit_temporal import action, assert_equal, classroom, input_bits, observed, panel
from .inputs import BASE, TEST, TRAIN
from .temporal_replay import replay
from .trials import read


def lookup(data):
    fields = {}
    for row in data:
        d = row["description"]
        v = (TRAIN + TEST)[d["seed"]]
        for j, t in enumerate(row["records"][0]["response"]["tests"]):
            q = "imcxwghry-"[j % 10]
            if q in "imcxwg":
                key = d["name"], v, q, int(j < 10)
                fields[key] = sum(2**i for i in t["cue"])
    return fields


def table(fields):
    queries = {}
    for k in ("both", "fixed", "either", "one", "twice", "point", "mixed"):
        for bits in product((0, 1), repeat=3):
            if k not in ("both", "fixed") and len(set(bits)) > 1:
                continue
            key = k + "_" + "".join(map(str, bits))
            queries[key] = []
            for v in ("zoom2", "joint", "bold"):
                for pair in ("im", "cx", "ic", "mx", "ix", "mc"):
                    items = []
                    for seq in (pair, pair[::-1]):
                        for q in "wg":
                            stim = tuple(
                                fields[k, v, a, b] for a, b in zip(q + seq, bits, strict=True)
                            )
                            items.append((seq, q, stim, v))
                    queries[key].append(items)
    return queries


def index(r):
    spikes = {}
    for rec in r["tests"][:-1]:
        event = observed(rec)
        key = input_bits(event)
        if key in spikes:
            raise ValueError("repeated image stream")
        spikes[key] = action(event), (event.get(7901, 0) >> 480) % 2**128
    return spikes


def verify_row(worlds, panels, fields, goals):
    maps = [index(r) for r in worlds]
    required = {s for groups in panels.values() for g in groups for _, _, s, _ in g}
    if any(set(m) != required for m in maps):
        raise ValueError("missing or additional presentation")
    result = {}
    complete = defaultdict(list)
    for k, groups in panels.items():
        stats = defaultdict(list)
        for group in groups:
            success = []
            copied = []
            for pair, q, s, v in group:
                for w, data in enumerate(maps):
                    command, activity = data[s]
                    u = (q == "g") ^ w
                    y = goals[pair[u]]
                    ref = fields["fixed", v, pair[u], 0]
                    stats["correct"].append(command == y)
                    stats["quiet"].append(command is None)
                    stats["tie"].append(command == -1)
                    stats["routed"].append(activity == s[u + 1])
                    stats["reference"].append(activity == ref)
                    success.append(command == y)
                    copied.append(activity == ref)
            stats["full"].append(all(success))
            stats["exact"].append(all(copied))
        result[k] = {label: mean(xs) for label, xs in stats.items()}
        complete[k.split("_")[0]].append(stats["full"])
    for k in ("both", "fixed"):
        result[k + "_all"] = {
            "complete": mean(all(vals) for vals in zip(*complete[k], strict=True))
        }
    return result


def audit(rows, estimates):
    field = lookup(read(BASE / "results/polar.json.gz"))
    cases = table(field)
    stats = Counter()
    visited = set()
    for row in rows:
        meta = row["description"]
        seed, k = meta["seed"], meta["name"]
        if (seed, k) in visited:
            raise ValueError("repeated study")
        visited.add((seed, k))
        worlds = [r["response"] for r in row["records"]]
        ports = list(range(4))
        random.Random(f"ports/{seed}").shuffle(ports)
        labels = dict(zip("imcx", ports, strict=True))
        classroom("SS", list(panel(seed, True)), labels, worlds)
        for r in worlds:
            if len(r["tests"]) != 1 + estimates["unique_probes"] or r["tests"][-1]["events"]:
                raise ValueError("invalid or active blank")
            stats.update(replay(r))
            stats["runs"] += 1
        scores = verify_row(worlds, cases, field, labels)
        for stage, rates in scores.items():
            assert_equal(rates, estimates["starts"][str(seed)][k][stage])
    if visited != set(product(range(30500, 30524), ("lateral", "cut", "constant"))):
        raise ValueError("missing runs")
    for name, p in estimates["means"].items():
        for stage, metrics in p.items():
            assert_equal(
                metrics,
                {k: mean(s[name][stage][k] for s in estimates["starts"].values()) for k in metrics},
            )
    return dict(stats)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(audit(read(args.archive), read(args.estimates)))
