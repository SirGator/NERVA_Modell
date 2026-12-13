"""Two levels of NERVA recruitment from sensory co-occurrences. Labels go to the outputs."""

import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import subprocess
import numpy as np
from .experiment import check, rng, dump, signature, save, read
from .score import interval, summary

SEEDS = range(12201, 12217)
MODES = ("aligned", "cross", "single", "immediate")
TASKS = ("rule", "random")
HEADS = ("lower", "upper", "mixed")


def digits(i):
    return [i // 64, 4 + i // 16 % 4, 8 + i // 4 % 4, 12 + i % 4]


def labels(seed, task):
    if task == "random":
        source = rng(seed, "unique")
        return [source.randrange(2) for _ in range(256)]
    check(task == "rule", "target")
    source = rng(seed, "rule")
    orientation = [source.randrange(2) for _ in range(4)]
    return [
        orientation[2 * (i // 128) + (i // 32 % 2)] ^ (i // 64 % 2) ^ (i // 16 % 2)
        for i in range(256)
    ]


def partition(seed):
    a, b, u, v = [], [], [], []
    for i in range(256):
        observed = i // 16 % 2 == i % 2
        (a if observed and i < 128 else b if observed else u if i < 128 else v).append(i)
    for k, g in enumerate((a, b)):
        rng(seed, f"stage-{k}").shuffle(g)
    return a, b, u, v


def protocol(seed, mode, task):
    check(mode in MODES, "exposure")
    pairs = ((0, 2), (1, 3)) if mode == "cross" else ((0, 1), (2, 3))
    prior = [[4 * a + i, 4 * b + j] for a, b in pairs for i, j in product(range(4), repeat=2)]
    rng(seed, "pre-exposure").shuffle(prior)
    if mode == "single":
        prior = [[x] for pair in prior for x in pair]
    teach = labels(seed, task)
    a, b, _, _ = partition(seed)
    train = [[[digits(i), teach[i]] for i in group] for group in (a, b)]
    return dict(
        window=int(mode != "immediate"),
        exposure=prior,
        lessons=train,
        probes=[digits(i) for i in range(256)],
    )


def collect(binary, out, workers=3):
    out.mkdir(exist_ok=False)
    check(1 <= workers <= 8, "workers")

    def one(seed):
        rows = [(mode, task, protocol(seed, mode, task)) for mode, task in product(MODES, TASKS)]
        stream = b"".join(dump(x) + b"\n" for _, _, x in rows)
        proc = subprocess.run(
            [binary.resolve(), "hierarchy"], input=stream, stdout=subprocess.PIPE, check=True
        )
        rec = {}
        for (m, t, cfg), line in zip(rows, proc.stdout.splitlines(), strict=True):
            rec[m + "-" + t] = dict(request=signature(cfg), response=json.loads(line))
        save(out / f"{seed}.json.gz", rec)
        print("world", seed, flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one, SEEDS))


def supports(edges, strict=True):
    src = defaultdict(set)
    for i, j, w in edges:
        check(
            0 < w <= 1 and ((0 <= i < 16 <= j < 48) or (16 <= i < 48 <= j < 176)),
            "wrong connection",
        )
        src[j].add(i)
    if strict:
        check(all(len(x) == 2 for x in src.values()), "unexpected support size")
    return src


def inspect(seed, mode, task, record):
    cfg = protocol(seed, mode, task)
    check(record["request"] == signature(cfg), "changed protocol")
    r = record["response"]
    check(r["contacts"] == 5248 and r["neurons"] == 182, "tissue")
    expected = {tuple(sorted(x)) for x in cfg["exposure"] if len(x) == 2}
    early = supports(r["before"])
    check(
        {tuple(sorted(x)) for x in early.values()} == expected and len(early) == len(expected),
        "unlearned exposure",
    )
    a, b, u, v = partition(seed)
    outcomes = np.array(labels(seed, task))
    metrics = {h: {} for h in HEADS}
    maps = [r["before"]]
    for j, (stage, state) in enumerate(zip(("A", "B"), r["states"], strict=True)):
        learned = a if j == 0 else a + b
        scoped = mode != "immediate"
        links = supports(state["inner"], scoped)
        changed = sum(links[k] != v for k, v in early.items())
        maps.append(state["inner"])
        if scoped:
            check(changed == 0, "changed grouping")
            check(len(links) == (0 if mode == "single" else 32 + len(learned)), "joint cells")
        check(len(state["active"]) == 256, "missing probe")
        for i, cells in enumerate(state["active"]):
            if not scoped:
                continue
            first = {x for x in cells if x < 48}
            second = {x for x in cells if x >= 48}
            check(len(first) == (0 if mode == "single" else 2), "first layer")
            check(len(second) == int(i in learned and mode != "single"), "second layer")
            if first:
                check(
                    set.union(*(early[x] for x in first)) == set(digits(i)), "wrong representation"
                )
            if second:
                check(links[next(iter(second))] == first, "wrong binding")
        amps = np.array(state["volts"], dtype=np.float32)
        check(amps.shape == (256, 6) and np.isfinite(amps).all(), "voltage")
        for n, h in enumerate(HEADS):
            z = amps[:, 2 * n + 1] - amps[:, 2 * n]
            correct = (z > 0) == outcomes
            for label, idx in (
                ("old", a),
                ("new", b),
                ("transfer_old", u),
                ("transfer_new", v),
                ("transfer", u + v),
                ("observed", learned),
            ):
                metrics[h][stage + "_" + label] = float(correct[idx].mean())
            without = np.array(
                [
                    not any(
                        (cell < 48 if n == 0 else cell >= 48 if n == 1 else True) for cell in row
                    )
                    for row in state["active"]
                ]
            )
            check(
                np.all(amps[without, 2 * n : 2 * n + 2] == 0),
                "silent probe retained stale potential",
            )
            metrics[h][stage + "_tied"] = float((z == 0).mean())
            metrics[h][stage + "_silent"] = float(without.mean())
            metrics[h][stage + "_contaminated"] = changed
            metrics[h][stage + "_upper"] = sum(k >= 48 for k in links)
            metrics[h][stage + "_active"] = float(np.mean([len(c) > 0 for c in state["active"]]))
    return metrics, signature(maps)


def evaluate(folder, out):
    draws = np.random.default_rng(12231).integers(16, size=(2000, 16))
    stats = defaultdict(list)
    roles = Counter()
    for seed in SEEDS:
        rec = read(folder / f"{seed}.json.gz")
        for mode in MODES:
            hashes = set()
            for task in TASKS:
                name = mode + "-" + task
                metrics, stamp = inspect(seed, mode, task, rec[name])
                hashes.add(stamp)
                for h, v in metrics.items():
                    stats[name + "-" + h].append(v)
            check(len(hashes) == 1, "labels affect hidden layers")
            if mode == "aligned":
                edges = supports(rec[mode + "-rule"]["response"]["before"])
                roles[tuple(sorted(edges[min(edges)]))] += 1

    def paired(a, b, k):
        delta = [x[k] - y[k] for x, y in zip(stats[a], stats[b], strict=True)]
        return interval(np.array(delta), draws)

    report = dict(
        count=len(SEEDS) * len(MODES) * len(TASKS),
        first_cell_variants=len(roles),
        table={k: summary(v) for k, v in stats.items()},
        primary=paired("aligned-rule-lower", "cross-rule-lower", "B_transfer"),
        old=paired("aligned-rule-lower", "cross-rule-lower", "B_old"),
        random=paired("aligned-random-upper", "aligned-random-lower", "B_observed"),
    )
    with out.open("xb") as f:
        f.write(dump(report) + b"\n")
    print("hierarchy", report["primary"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, default=3)
    args = p.parse_args()
    collect(**vars(args))
    evaluate(args.out, args.out.parent / "hierarchy.json")
