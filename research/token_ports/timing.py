"""Recompute early sensory decisions using only the prefix available at each time."""
import argparse
from collections import Counter
from math import exp, isfinite
from pathlib import Path
import subprocess

from audit import require, rows
from four import ARMS, audit, read_trace, winner
from placement import HERE, MODEL, measure

FIXED = tuple(("fixed", t) for t in range(5, 51, 5))
ADAPTIVE = tuple(("lead", t) for t in (0, 0.25, 0.5, 0.75, 1, 1.5))
BASE = FIXED[-1]


def observations(row):
    """Emit cumulative spike counts and actual trace leaders, in causal order."""
    before = read_trace(row, "before")
    counts = (0,) * 4
    decay = exp(-0.1)
    records = row["prefixes"].split("/")
    require(len(records) == 9, "missing prefix")
    for t in range(5, 51, 5):
        if t < 50:
            parts = records[t//5 - 1].split(",")
            require(len(parts) == 8, "wrong port count")
            trace = tuple(map(float, parts[:4]))
            current = tuple(map(int, parts[4:]))
        else:
            trace = read_trace(row, "out")
            current = tuple(int(row[f"spikes{j}"]) for j in range(4))
        for i in range(4):
            n = current[i] - counts[i]
            fresh = trace[i] - decay * before[i]
            require(isfinite(trace[i]) and trace[i] >= 0 and n >= 0 and
                    n * decay - 1e-5 <= fresh <= n + 1e-5, "invalid spike history")
        top = winner(trace)
        lead = 0.0 if top is None else trace[top] - max(trace[i] for i in range(4) if i != top)
        active = top is not None and current[top] > 0
        yield t, top if active else None, lead
        before, counts = trace, current


def decide(history, key):
    kind, limit = key
    for t, active, lead in history:
        if t == 50 or (t == limit if kind == "fixed" else active is not None and lead >= limit):
            return t, active
    raise ValueError("missing terminal read")


def evaluate(path, series, keys):
    control = audit(path, series, (32, 50))
    if series == "development":
        old = HERE / "strength" / "development" / "32-1500"
        require(list(rows(old / "edges.tsv")) == list(rows(path / "edges.tsv")), "contacts changed")
        for prior, row in zip(rows(old / "results.tsv"), rows(path / "results.tsv"), strict=True):
            del row["prefixes"]
            require(prior == row, "a prefix observation changed an end-of-frame result")
    results = {k: {arm: (Counter(), Counter()) for arm in ARMS} for k in keys}
    for row in rows(path / "results.tsv"):
        tag = int(row["seed"]), int(row["index"])
        label = (int(row["class"]) + int(row["swap"])) % 4
        timeline = tuple(observations(row))
        for key in keys:
            t, active = decide(timeline, key)
            hits, times = results[key][row["arm"]]
            hits[tag] += active == label
            times[t] += 1
    scores = {}
    for key in keys:
        total = {}
        for arm in ARMS:
            hits, times = results[key][arm]
            histogram = Counter(hits.values())
            n = len(hits)
            require(sum(times.values()) == 4*n, "missing time")
            elapsed = sum(t*c for t, c in times.items()) / (n*4)
            total[arm] = histogram[4]
            if arm == "paired":
                graph = Counter()
                for (seed, _), v in hits.items():
                    graph[seed] += (v == 4) - (v == 0)
                scores[key] = sum(graph.values()), sum(hits.values()), elapsed, graph
                print(series, *key, "score", sum(graph.values()), "hist",
                      [histogram[i] for i in range(5)], "single", sum(hits.values()),
                      "mean_ms", round(elapsed, 4), "times", sorted(times.items()))
        success = (10 * total["paired"] >= 7 * n and
                   all(4*(total["paired"] - total[a]) >= n for a in ARMS[1:]))
        if key == BASE:
            require(total["paired"] == control, "terminal inconsistency")
        print("all", total, "of", n, "pass", success)
    return scores


def choose(scores, grid):
    return min(grid, key=lambda k: (-scores[k][0], -scores[k][1], scores[k][2], k[1]))


def collect(path, series):
    time, peak = measure(path, ["--four", "--timing", series, "32", "50"])
    (path / "resources.tsv").write_text(f"elapsed_s\tpeak_KiB\n{time:.6f}\t{peak}\n")


def study(root, run=False):
    if run:
        collect(root / "development", "development")
    scores = evaluate(root / "development", "development", FIXED + ADAPTIVE)
    fixed, adaptive = choose(scores, FIXED), choose(scores, ADAPTIVE)
    print("chosen", fixed, adaptive, flush=True)
    if run:
        collect(root / "timing", "timing")
    final = evaluate(root / "timing", "timing", tuple(dict.fromkeys((BASE, fixed, adaptive))))
    for old, new in dict.fromkeys(((BASE, fixed), (BASE, adaptive), (fixed, adaptive))):
        if old == new:
            continue
        gain, hits = [final[new][i] - final[old][i] for i in range(2)]
        wins = sum(final[new][3][i] > final[old][3][i] for i in range(15141, 15161))
        print(old, "to", new, "points", gain, "singles", hits, "wins", wins,
              "effect", gain >= 96 and wins >= 15 and hits > 0)
    for series in ("development", "timing"):
        print(series, next(rows(root / series / "resources.tsv")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "timing")
    args = parser.parse_args()
    if args.run:
        args.run.mkdir(parents=True, exist_ok=False)
        subprocess.run(["cargo", "build", "--release", "--example", "token_binding", "--locked"],
                       cwd=MODEL, check=True)
    study(args.run or args.report, args.run is not None)


if __name__ == "__main__":
    main()
