"""Audit every teaching prefix against the capacity bound, including reordered controls."""

import argparse
from collections import Counter
from itertools import combinations
from math import comb
from pathlib import Path
from capability_lab.choice import call
from capability_lab.experiment import check, read, save
from corroboration.evaluate import write
from .storage import SEEDS, world, plan


def walk(order, group):
    needed = 32
    path = [needed]
    for i in order:
        needed += 1 if i in group["novel"] else -1
        path.append(needed)
    check(needed == 32, "changed final load")
    return path


def all_orders():
    hist = Counter()
    for up in combinations(range(16), 8):
        hist[max(walk(range(16), dict(novel=up)))] += 1
    check(sum(hist.values()) == comb(16, 8), "permutation count")
    return {str(k): v for k, v in sorted(hist.items())}


def inspect(binary, prior, seed):
    task, phases, meta = world(seed)
    old = read(prior / "trials" / f"{seed}.json.gz")
    check(old["world"] == meta and old["base"]["frames"][0]["mean"] == meta["rule"], "world drift")
    group = meta["groups"]
    c = group["c"]
    lookup = dict(zip(c, phases[-1]["lessons"], strict=True))
    orders = dict(
        original=c,
        reversed=c[::-1],
        release=group["revert"] + group["novel"],
        insert=group["novel"] + group["revert"],
    )
    budget = list(range(32, 41))
    requests = []
    for order in orders.values():
        trace = phases[:2] + [dict(lessons=[lookup[i]], probes=[]) for i in order]
        trace[-1]["probes"] = phases[-1]["probes"]
        requests.append(
            dict(
                op="stream",
                state=old["base"]["state"],
                plans=[plan("selective", n) for n in budget],
                phases=trace,
            )
        )
    outputs = call(binary, "allocate", requests)
    report = {}
    for (name, order), records in zip(orders.items(), outputs, strict=True):
        ideal = walk(order, group)
        curves = []
        for n, r in zip(budget, records, strict=True):
            f = r["frames"]
            if name in ("original", "reversed") and n == 32:
                source = old["run" if name == "original" else "reverse"]["results"]["selective-32"]
                check(
                    source["image"] == r["image"]
                    and source["frames"][-1]["probes"] == f[-1]["probes"],
                    "phase presentation changed answer",
                )
            faults = sum(
                a["choice"] != y for a, y in zip(f[-1]["probes"], meta["after"], strict=True)
            )
            used = [k["used"] for k in f[1:]]
            evictions = sum(k["costs"]["evicted"] for k in f)
            check((evictions == 0) == (max(ideal) <= n), "peak law violated")
            check(faults == 32 - used[-1], "stale slot or incorrect target")
            check(all(u <= min(t, n) for u, t in zip(used, ideal, strict=True)), "over-allocation")
            curves.append(dict(capacity=n, used=used, evictions=evictions, errors=faults))
        report[name] = dict(ideal=ideal, peak=max(ideal), curves=curves)
    return report


def run(binary, prior, out):
    records = [inspect(binary, prior, seed) for seed in SEEDS]
    save(out / "histories.json.gz", records)
    results = {}
    for name in records[0]:
        peaks = Counter(r[name]["peak"] for r in records)
        series = []
        for i in range(9):
            c = [r[name]["curves"][i] for r in records]
            series.append(
                dict(
                    budget=i + 32,
                    perfect=sum(x["errors"] == 0 for x in c),
                    errors=sum(x["errors"] for x in c),
                    overflow=sum(x["evictions"] > 0 for x in c),
                )
            )
        print(name, peaks, series[0])
        results[name] = dict(peaks={str(n): v for n, v in peaks.items()}, series=series)
    write(out / "peaks.json", dict(orders=all_orders(), results=results))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "prior", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
