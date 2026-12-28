"""Audit four overlapping classes under all cyclic reassignments of their names."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from math import exp, isfinite
from pathlib import Path
import subprocess

from audit import require, rows, structures
from placement import HERE, MODEL, measure

CYCLE = tuple(map(int, "0010203112132233"))
GRID = tuple(product((8, 16), (0, 50)))
ARMS = ("paired", "random", "base", "independent")


def folder(root, series, key):
    return root / series / f"{key[0]}-{key[1]}"


def read_trace(row, field):
    values = tuple(float(row[field + str(i)]) for i in range(4))
    require(all(isfinite(value) and value >= 0 for value in values), "invalid activity")
    return values


def winner(trace):
    maximum = max(trace)
    return trace.index(maximum) if trace.count(maximum) == 1 else None


def audit(directory, series, key, *, by_graph=None, net_score=None, train_gap_ms=0):
    confirm = series != "development"
    seeds = {"development": range(15071, 15081), "confirmation": range(15081, 15101),
             "reach": range(15101, 15121), "strength": range(15121, 15141),
             "timing": range(15141, 15161), "appearance": range(15161, 15181),
             "correlation": range(15181, 15201), "integration": range(15201, 15221),
             "competition": range(15221, 15241)}[series]
    cycle = CYCLE[::-1] if confirm else CYCLE
    classes = cycle * 3
    require(Counter(zip(classes[-1:] + classes, classes)) == Counter(
        {k: 3 for k in product(range(4), repeat=2)}), "unequal transitions")
    rounds, gap = key
    _, contacts = structures(directory, seeds, ARMS, rounds, 4)
    observations = {}
    for row in rows(directory / "results.tsv"):
        tag = int(row["seed"]), int(row["swap"]), row["arm"]
        index = int(row["index"])
        require(0 <= index < 48 and tag in contacts and (tag, index) not in observations,
                "unknown, missing or repeated example")
        visits = classes[:index].count(classes[index])
        start = 1 + 64 * 98000 + 63 * train_gap_ms * 1000 + index * 50000 + (index + 1) * gap * 1000
        expected = classes[index], 2 + visits // 2, (190, 235)[visits % 2], start, start + 49999
        observed = tuple(int(row[k]) for k in ("class", "omit", "light", "start_us", "end_us"))
        require(expected == observed, "time or stimulus changed")
        spikes = tuple(int(row[f"spikes{j}"]) for j in range(4))
        require(min(spikes) >= 0, "negative spike count")
        observations[tag, index] = (read_trace(row, "before"), read_trace(row, "in"),
                                    read_trace(row, "out"), spikes)
    require(len(observations) == 48 * len(contacts), "missing frames")
    if not gap:
        for seed, swap in product(seeds, range(4)):
            first = [observations[(seed, swap, arm), 0][0] for arm in ARMS[:3]]
            require(len(set(first)) == 1, "paired initial state changed")
        for tag, i in product(contacts, range(1, 48)):
            require(observations[tag, i - 1][2] == observations[tag, i][0], "trace discontinuity")
    # Each current spike contributes a factor between exp(-dt/tau) and 1.
    # All four outputs have tau = 50 ms, the duration of one test window.
    silent = changes = near_ties = 0
    worst = 0.0
    for before, _, after, counts in observations.values():
        for i, n in enumerate(counts):
            fresh = after[i] - exp(-1) * before[i]
            worst = max(worst, n * exp(-1) - fresh, fresh - n)
        pred = winner(after)
        silent += not any(counts)
        overtook = pred is not None and before[pred] < max(before)
        changes += overtook
        if ((not any(counts) and pred != winner(before))
                or (overtook and counts[pred] == 0)):
            # An FP32 trace can round to or from a tie, even in silence.
            # Only the consistency check permits rounding. The reported
            # decisions below always require the original strict comparison.
            old = sorted(before, reverse=True)
            new = sorted(after, reverse=True)
            require(old[0] - old[1] < 2e-6 and new[0] - new[1] < 2e-6,
                    "material change of winner without a spike")
            near_ties += 1
    require(worst < 1e-5, "activity inconsistent with the observed spike counts")
    print(series, *key, "silent", silent, "changes", changes, "roundoff", worst, "near_ties", near_ties)
    total = {}
    for arm in ARMS:
        counts, confusion, graph, histogram = Counter(), Counter(), Counter(), Counter()
        for seed, i in product(seeds, range(48)):
            c = classes[i]
            frame = Counter()
            for swap in range(4):
                _, inputs, outputs, spikes = observations[(seed, swap, arm), i]
                target = (c + swap) % 4
                pred = winner(outputs)
                frame["input"] += winner(inputs) == target
                frame["strict"] += pred == target
                frame["active"] += pred == target and spikes[target] > 0
                counts["no_spike"] += not any(spikes)
                if pred is None:
                    confusion["tie"] += 1
                else:
                    inferred = (pred - swap) % 4
                    if inferred == c:
                        confusion["correct"] += 1
                    elif inferred == c ^ 1:
                        confusion["opposite"] += 1
                    else:
                        confusion["overlap"] += 1
                    if inferred != c and inferred == classes[i - 1]:
                        confusion["previous"] += 1
            counts.update(frame)
            histogram[frame["active"]] += 1
            if arm == "paired" and net_score is not None:
                net_score[seed] += (frame["active"] == 4) - (frame["active"] == 0)
                net_score["single"] += frame["active"]
            for name in ("input", "strict", "active"):
                counts[name + "_all"] += frame[name] == 4
            graph[seed] += frame["active"] == 4
            counts["repeat" if c == classes[i - 1] else "switch"] += frame["active"] == 4
        require(sum(graph.values()) == counts["active_all"] == counts["repeat"] + counts["switch"],
                "inconsistent grouping")
        total[arm] = counts["active_all"]
        print(arm, dict(counts), "contacts", sum(len(batch) for tag, batches in contacts.items()
                                                  if tag[2] == arm for batch in batches))
        if arm == "paired":
            if by_graph is not None:
                by_graph.update(graph)
            print("active histogram", [histogram[i] for i in range(5)])
            print("class errors", dict(confusion), "by graph", list(graph.values()))
    size = 48 * len(seeds)
    passed = (10 * total["paired"] >= 7 * size and
              all(4 * (total["paired"] - total[a]) >= size for a in ARMS[1:]))
    print("complete", total, "of", size, "pass", passed, flush=True)
    return total["paired"]


def study(root, series, keys, jobs=0):
    def execute(key):
        path = folder(root, series, key)
        t, peak = measure(path, ["--four", series, *map(str, key)])
        (path / "resources.tsv").write_text(f"elapsed_s\tpeak_KiB\n{t:.6f}\t{peak}\n")
    if jobs:
        with ThreadPoolExecutor(jobs) as pool:
            list(pool.map(execute, keys))
    require(set((root / series).iterdir()) == {folder(root, series, k) for k in keys},
            "unexpected experiment")
    if series == "development":
        for rounds in (8, 16):
            by_pause = [(folder(root, series, (rounds, ms)) / "edges.tsv").read_bytes()
                        for ms in (0, 50)]
            require(by_pause[0] == by_pause[1], "test delays changed growth")
    return {key: audit(folder(root, series, key), series, key) for key in keys}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "four")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    root = args.run or args.report
    jobs = args.jobs if args.run else 0
    if args.run:
        require(jobs > 0, "invalid parallelism")
        root.mkdir(parents=True, exist_ok=False)
        subprocess.run(["cargo", "build", "--release", "--example", "token_binding", "--locked"],
                       cwd=MODEL, check=True)
    scores = study(root, "development", GRID, jobs)
    best = min(GRID, key=lambda k: (-scores[k], k[1], k[0]))
    print("selected", best, flush=True)
    study(root, "confirmation", [best], jobs)
    usage = [next(rows(p)) for p in root.glob("*/*/resources.tsv")]
    require(len(usage) == 5, "incomplete resource data")
    print("elapsed_s sum", sum(float(r["elapsed_s"]) for r in usage),
          "peak_KiB", max(int(r["peak_KiB"]) for r in usage))


if __name__ == "__main__":
    main()
