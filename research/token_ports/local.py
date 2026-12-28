"""Recompute sparse local formation on a single sensory trajectory per assignment."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from math import exp
from pathlib import Path
import gzip
import hashlib
import lzma
import subprocess

from audit import require, rows
from four import CYCLE, read_trace, winner
from placement import HERE, MODEL, measure

GRID = ("raw", "centered", "excitation", "later")
DEV = range(15071, 15081)
FRESH = range(15241, 15261)
CONTROLS = ("local", "base", "random", "independent", "block-e", "block-i")


def collect(path, seeds, command, jobs, *, compact=False):
    path.mkdir(parents=True, exist_ok=False)

    def simulate(seed):
        folder = path / str(seed)
        elapsed, peak = measure(folder, command(seed))
        print(seed, elapsed, peak, flush=True)
        return f"{seed}\t{elapsed:.6f}\t{peak}\n"

    with ThreadPoolExecutor(jobs) as pool:
        records = list(pool.map(simulate, seeds))
    (path / "resources.tsv").write_text("seed\telapsed_s\tpeak_KiB\n" + "".join(records))
    for name in ("results.tsv", "edges.tsv"):
        pack(path, seeds, name, compact)


def pack(path, seeds, name, compact):
    """Stream each seed once, then check the complete decoded archive."""
    archive = path / (name + (".xz" if compact else ".gz"))
    source_hash = hashlib.sha256()
    opener = lzma.open if compact else gzip.open
    writer = (lzma.open(archive, "xb", preset=5) if compact
              else gzip.GzipFile(archive, "xb", mtime=0))
    header = None
    with writer as output:
        for seed in seeds:
            with (path / str(seed) / name).open("rb") as f:
                columns = f.readline()
                if header is None:
                    header = columns
                    source_hash.update(columns)
                    output.write(columns)
                require(columns == header and columns.endswith(b"\n"), "broken batch header")
                last = None
                while data := f.read(1 << 20):
                    source_hash.update(data)
                    output.write(data)
                    last = data[-1:]
                require(last == b"\n", "broken batch")
    with opener(archive, "rb") as f:
        digest = hashlib.sha256()
        while data := f.read(1 << 20):
            digest.update(data)
    require(source_hash.digest() == digest.digest(), "bad archive")


def trial(path, dev, choice, jobs):
    series = "development" if dev else "confirmation"
    extra = [] if dev else [choice]
    collect(path / series, DEV if dev else FRESH, lambda seed: [
        "--four", "--local", series, str(seed), *extra], jobs)


def layout(path, seeds, arms):
    ports, edges = {}, {}
    signs = {}
    for r in rows(path / "edges.tsv"):
        seed, swap, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        ids = tuple(map(int, r["ports"].split(",")))
        require(len(set(ids)) == len(ids) == 8 and ports.setdefault(seed, ids) == ids,
                "changed port assignments")
        require(k not in edges and float(r["weight"]) == 1.5 / 32, "contact budget")
        formed = []
        for edge in r["contacts"].split(","):
            if edge == "-":
                continue
            link, sign = edge.split(":")
            i, j = map(int, link.split(">"))
            require(i not in ids and j in ids and sign in ("E", "I")
                    and signs.setdefault((seed, i), sign) == sign, "invalid source")
            formed.append((i, j, sign))
        require(len(formed) == len(set(formed))
                and max(Counter(j for i, j, p in formed).values(), default=0) <= 32, "duplicate or over budget")
        if arm in ("excitation", "reference"):
            require(all(p == "E" for i, j, p in formed), "unexpected inhibitory contact")
        if arm == "base":
            require(not formed, "growth in empty control")
        edges[k] = formed
    require(set(edges) == set(product(seeds, range(4), arms)), "missing topology")
    if "local" in arms:
        for seed, swap in product(seeds, range(4)):
            ref = edges[seed, swap, "local"]
            require(ref == edges[seed, swap, "block-e"] == edges[seed, swap, "block-i"],
                    "intervention changed the proposed set")
            require([(j, p) for i, j, p in ref] ==
                    [(j, p) for i, j, p in edges[seed, swap, "random"]], "random source signs")
    return ports, edges


def score(path, seeds, arms, cycle, extra_cycles=None):
    def classes_for(seed, arm):
        if callable(cycle):
            return cycle(seed, arm)
        return cycle[arm] if isinstance(cycle, dict) else cycle

    classes_by_run = {(s, a): classes_for(s, a) * 3 for s, a in product(seeds, arms)}
    observations = {}
    raw = []
    for r in rows(path / "results.tsv"):
        seed, swap, arm, index = k = int(r["seed"]), int(r["swap"]), r["arm"], int(r["index"])
        require(k not in observations and index in range(48), "repeated or invalid test")
        classes = classes_by_run[seed, arm]
        visits = classes[:index].count(classes[index])
        training = 64 + 16 * (extra_cycles[arm] if extra_cycles else 0)
        start = 1 + training * 98000 + 50000 + index * 100000
        expected = classes[index], 2 + visits // 2, (190, 235)[visits % 2], start, start + 49999
        observed = tuple(int(r[x]) for x in ("class", "omit", "light", "start_us", "end_us"))
        require(observed == expected, "non-matched timing or stimulus")
        before, inputs, outputs = [read_trace(r, x) for x in ("before", "in", "out")]
        counts = tuple(int(r["spikes" + str(i)]) for i in range(4))
        for pre, post, n in zip(before, outputs, counts):
            fresh = post - pre * exp(-1)
            require(n >= 0 and n*exp(-1) - 1e-5 <= fresh <= n + 1e-5, "invalid trace")
        pred = winner(outputs)
        target = (classes[index] + swap) % 4
        observations[k] = pred == target and counts[target] > 0
        if arm == "reference":
            raw.append(dict(r, arm="paired"))
    require(set(observations) == set(product(seeds, range(4), arms, range(48))), "missing probes")
    result = {}
    for arm in arms:
        by_graph = {}
        for seed in seeds:
            hist = Counter(sum(observations[seed, swap, arm, i] for swap in range(4))
                           for i in range(48))
            by_graph[seed] = (hist[4]-hist[0], hist[4], sum(k*v for k, v in hist.items()))
        result[arm] = (tuple(map(sum, zip(*by_graph.values()))), by_graph)
    return result, raw


def resources(path, seeds):
    records = list(rows(path / "resources.tsv"))
    require([int(r["seed"]) for r in records] == list(seeds), "missing process")
    print("seconds", round(sum(float(r["elapsed_s"]) for r in records), 3),
          "peak KiB", max(int(r["peak_KiB"]) for r in records))


def compare(results, arm, ref="reference"):
    local, per_local = results[arm]
    old, per_old = results[ref]
    wins = sum(per_local[seed][0] > x[0] for seed, x in per_old.items())
    print(arm, "points difference", local[0]-old[0], "wins", wins,
          "passes", local[0]-old[0] >= 96 and wins >= 14 and local[2] >= old[2])
    print("quality", local[1] >= 672 and all(local[1] - results[a][0][1] >= 240
                                             for a in ("base", "random", "independent")))


def report(path, dev):
    seeds, arms = (DEV, ("reference", *GRID)) if dev else (FRESH, ("reference", *CONTROLS))
    _, edges = layout(path, seeds, arms)
    results, raw = score(path, seeds, arms, CYCLE if dev else CYCLE[::-1])
    for arm in arms:
        signs = Counter(p for k, contacts in edges.items() if k[2] == arm for _, _, p in contacts)
        print(arm, *results[arm][0], dict(signs))
    resources(path, seeds)
    if dev:
        old = HERE / "competition/development/0/results.tsv"
        require([r for r in rows(old) if r["arm"] == "paired"] == raw, "old decision changed")
        best = max(GRID, key=lambda a: results[a][0])
        print("selected", best, flush=True)
        return best
    compare(results, "local")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "local")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    root = args.run or args.report
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        trial(root, True, None, args.jobs)
    best = report(root / "development", True)
    if args.run:
        trial(root, False, best, args.jobs)
    report(root / "confirmation", False)


if __name__ == "__main__":
    main()
