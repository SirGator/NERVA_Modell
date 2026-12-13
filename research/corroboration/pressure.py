"""Retention and new learning after an identical, previously verified correction."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from capability_lab.choice import exceptions, task, call, selection
from capability_lab.experiment import check, rng, read, save
from capability_lab.hierarchy import labels, partition, digits
from .active import target, interval
from .writeback import SEEDS
from .evaluate import write

CAPACITY = {"small": (128, 128), "middle": (192, 192), "blocked": (256, 128), "large": (256, 256)}


def curriculum(seed):
    a, b, u, v = partition(seed)
    fresh = u + v
    draw = rng(seed, "pressure")
    draw.shuffle(fresh)
    opposite = set(draw.sample(sorted(fresh), 64))
    rule = labels(seed, "rule")
    lessons = [[digits(i), int(rule[i]) ^ int(i in opposite)] for i in fresh]
    check(not set(a + b) & set(fresh) and len(fresh) == len(set(fresh)) == 128, "old examples")
    return fresh, lessons


def run_pair(binary, root, seed):
    original = read(root / "returns" / f"{seed}.json.gz")
    fresh, lessons = curriculum(seed)
    keys = [(side, name) for side in range(2) for name in CAPACITY]
    jobs = []
    for side, name in keys:
        size, available = CAPACITY[name]
        plan = original["arms"][side]["plan"]
        jobs.append(
            dict(
                task(seed),
                review=plan["review"],
                continuation=dict(size=size, available=available, lessons=lessons),
            )
        )
    records = call(binary, "hierarchy", jobs)
    currents = []
    for (side, name), rec in zip(keys, records, strict=True):
        size, available = CAPACITY[name]
        base = original["initial"]["simulation"]
        check(rec["contacts"] == 5248 + 36 * (size - 128) and rec["neurons"] == 54 + size, "size")
        check(
            rec["before"] == base["before"] and rec["states"] == base["states"],
            "different instruction",
        )
        check(
            rec["review"]["late"] == original["arms"][side]["states"]["late"],
            "different starting state",
        )
        check(len(rec["continued"]) == 2, "missing period")
        for record in rec["continued"]:
            check(all(j < 48 + available for i, j, w in record["inner"]), "unexpected recruitment")
            check(
                all(j < 48 + available for group in record["active"] for j in group),
                "unavailable cell",
            )
            currents.append([p[:4] for p in record["volts"]])
    motors = call(binary, "relay", currents)
    body = [{}, {}]
    for i, ((side, name), rec) in enumerate(zip(keys, records, strict=True)):
        body[side][name] = dict(
            states=rec["continued"], motor=[v[0] for v in motors[2 * i : 2 * i + 2]]
        )
    return dict(order=fresh, lessons=lessons, sides=body)


def evaluate(seed, previous, result):
    a, b, _, _ = partition(seed)
    old = a + b
    disputed = exceptions(seed)
    normal = sorted(set(old) - set(disputed))
    fresh, lessons = curriculum(seed)
    check(result["lessons"] == lessons and result["order"] == fresh, "curriculum")
    rows = []
    for side, group in enumerate(result["sides"]):
        y, valid = target(seed, side)
        revised = sorted(set(disputed) - set(valid))
        for idx, (code, label) in zip(fresh, lessons, strict=True):
            check(code == digits(idx), "stimulus")
            y[idx] = label
        prior = selection(previous["arms"][side]["motor"][1])
        before = prior == y
        for name, rec in group.items():
            for n, motor, state in zip((64, 128), rec["motor"], rec["states"], strict=True):
                choice = selection(motor)
                correct = choice == y
                sets = [{j for j in group if j >= 48} for group in state["active"]]
                sources = {j for _, j, _ in state["inner"] if j >= 48}
                stats = dict(
                    old=float(correct[old].mean()),
                    disputed=float(correct[disputed].mean()),
                    stable=float(correct[normal].mean()),
                    valid=float(correct[valid].mean()),
                    corrected=float(correct[revised].mean()),
                    before=int(before[old].sum()),
                    learned=float(correct[fresh[:n]].mean()),
                    all=float(correct.mean()),
                    lost=int((before[old] & ~correct[old]).sum()),
                    gained=int((~before[old] & correct[old]).sum()),
                    unchanged=int((prior[old] == choice[old]).sum()),
                    silent=int((choice < 0).sum()),
                    recruited=len(sources),
                    active=len(set().union(*sets)),
                    unrepresented=sum(not sets[k] for k in fresh[:n]),
                    same_as_small=state == group["small"]["states"][n // 64 - 1],
                )
                if n < 128:
                    stats["unseen"] = float(correct[fresh[n:]].mean())
                rows.append(dict(side=side, stage=n, name=name, scores=stats))
    return rows


def summary(data):
    draws = np.random.default_rng(12781).integers(0, len(data), (4000, len(data)))
    out = {}
    for n in (64, 128):
        scores = {}
        for name in CAPACITY:
            rows = [
                [q["scores"] for q in table if q["stage"] == n and q["name"] == name]
                for table in data
            ]
            check(all(len(x) == 2 for x in rows), "unpaired")
            scores[name] = {
                k: np.asarray([[h[k] for h in row] for row in rows]).mean(axis=1)
                for k in rows[0][0]
            }
        comparisons = {}
        for a, b in [("large", "blocked"), ("middle", "small"), ("blocked", "small")]:
            comparisons[a + "-" + b] = {
                k: interval(scores[a][k], scores[b][k], draws) for k in scores[a]
            }
        out[str(n)] = dict(
            means={
                name: {k: float(v.mean()) for k, v in row.items()} for name, row in scores.items()
            },
            paired=comparisons,
        )
    return out


def run(binary, root, out):
    d = out / "pressure"
    d.mkdir()

    def one(seed):
        path = d / f"{seed}.json.gz"
        save(path, run_pair(binary, root, seed))
        previous = read(root / "returns" / path.name)
        rows = evaluate(seed, previous, read(path))
        print(seed, flush=True)
        return rows

    with ThreadPoolExecutor(max_workers=3) as pool:
        data = list(pool.map(one, SEEDS))
    report = summary(data)
    write(out / "worlds.json", data)
    write(out / "pressure.json", report)
    print(report["128"]["paired"]["large-blocked"]["learned"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "root", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
