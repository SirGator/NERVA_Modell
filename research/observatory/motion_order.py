"""Compare verified pointer movement order with shuffled displacements."""
import argparse
from bisect import bisect_right
from itertools import groupby
from pathlib import Path
from random import Random
from statistics import median, quantiles

from . import audit_task, journal


def reversals(vectors):
    returned = [x == -u and y == -v for (x, y), (u, v) in zip(vectors, vectors[1:])]
    lengths = [len(list(run)) for present, run in groupby(returned) if present]
    return (sum(lengths), sum(length for length in lengths if length >= 2), max(lengths, default=0))


def analyze(folder, through, chunk, permutations, seed):
    meta, rows, actions = audit_task.recorded_inputs(folder, through)
    windows = len(rows)
    if chunk < 1 or windows < chunk or windows % chunk or permutations < 2:
        raise ValueError("use whole positive intervals and at least two permutations")
    audited = audit_task.audit(folder, through=through)
    if not meta.get("parent") or meta.get("new_environment"):
        raise ValueError("use a continued desktop block with a saved initial pointer")
    parent = journal.validated(Path(meta["parent"]))
    position = tuple(parent["pointer"])
    times = [row["t"] for row in rows]
    intervals = [[] for _ in range(windows // chunk)]
    for action in actions:
        if action["origin"] != "neuronal" or action["type"] != "abs":
            continue
        target = tuple(action["values"])
        if target != position:
            window = bisect_right(times, action["t"]) - 1
            intervals[window // chunk].append(tuple(t - p for t, p in zip(target, position, strict=True)))
            position = target
    if sum(map(len, intervals)) != audited.get("position_changes", 0):
        raise ValueError("displacement count differs from the device audit")
    rng = Random(seed)
    names = ("returns", "returns_in_streaks", "longest_streak")
    reports = []
    for moves in intervals:
        actual = reversals(moves)
        permuted = moves.copy()
        reference = []
        for _ in range(permutations):
            rng.shuffle(permuted)
            reference.append(reversals(permuted))
        metrics = {}
        for name, value, sample in zip(names, actual, zip(*reference), strict=True):
            bounds = quantiles(sample, n=20, method="inclusive")
            metrics[name] = dict(observed=value, median=median(sample), p05=bounds[0], p95=bounds[-1],
                                 greater_or_equal=sum(item >= value for item in sample))
        reports.append(dict(moves=len(moves), metrics=metrics))
    return dict(seed=seed, permutations=permutations, windows=windows, chunk=chunk, intervals=reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--through", type=int, help="audit a prefix instead of the full sealed recording")
    parser.add_argument("--chunk", type=int, default=200)
    parser.add_argument("--permutations", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=54)
    args = parser.parse_args()
    journal.store(args.output, analyze(args.folder, args.through, args.chunk, args.permutations, args.seed))


if __name__ == "__main__":
    main()
