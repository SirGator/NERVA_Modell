"""Check uninterrupted sampling, choose pauses on development runs and confirm once."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
from itertools import product
from math import isfinite
from pathlib import Path
import subprocess

from audit import audit, require, rows
from placement import HERE, MODEL, measure

GRID = tuple(product((0, 50, 200), repeat=2))
TEST = '000010011010111100010111'
CONTROL = ('base', 'independent', 'random')


def folder(root, series, key):
    return root / series / f"{key[0]}-{key[1]}"


def verify(directory, series, key):
    flip = int(series == "confirmation")
    seeds = range(15051, 15071) if flip else range(15041, 15051)
    with redirect_stdout(io.StringIO()):
        scores = audit(directory, seeds, limit=8, paired_baseline=True)
    records, initial = {}, {}
    for r in rows(directory / "results.tsv"):
        seed, swap, arm = tag = int(r['seed']), int(r['swap']), r['arm']
        i = int(r['index'])
        side = int(TEST[i]) ^ flip
        occurrence = TEST[:i].count(TEST[i])
        start = 1 + 16 * 98000 + 15000 * key[0] + (i + 1) * 1000 * key[1] + i * 50000
        expected = side, 2 + occurrence // 2, (190, 235)[occurrence % 2], start, start + 49999
        observed = tuple(int(r[k]) for k in ('side', 'omit', 'light', 'start_us', 'end_us'))
        require(0 <= i < len(TEST) and observed == expected and (tag, i) not in records,
                "changed frame, timeline or duplicate")
        before = tuple(float(r[k]) for k in ('before0', 'before1'))
        after = tuple(float(r[k]) for k in ('out0', 'out1'))
        spikes = tuple(int(r[k]) for k in ('spikes0', 'spikes1'))
        require(all(0 <= x and isfinite(x) for x in before + spikes), "invalid observation")
        if not i and arm in ('paired', 'base', 'random') and not key[1]:
            require(initial.setdefault((seed, swap), before) == before,
                    "changed state while installing contacts")
        if not key[1] and i:
            require(before == records[tag, i - 1][0], "state discontinuity")
        records[tag, i] = after, spikes
    metrics = {arm: scores['output', arm][0] for arm in (*CONTROL, 'paired', 'silent')}
    events, wins = Counter(), Counter()
    for seed, i in product(seeds, range(len(TEST))):
        target = int(TEST[i]) ^ flip
        changed = 'switch' if TEST[i] != TEST[i-1] else 'repeat'
        for j in (0, 1):
            values = [records[(seed, swap, 'paired'), i][j] for swap in range(2)]
            good = all(v[target ^ k] > v[1 ^ target ^ k] for k, v in enumerate(values))
            events[j, changed] += good
            if j == 0:
                wins[seed] += good
        events["silent"] += sum(sum(records[(seed, k, 'paired'), i][1]) == 0 for k in range(2))
    # Post-hoc checks for residual traces. Do not select any parameters by these scores.
    for arm in (*CONTROL, 'paired', 'silent'):
        diagnostics = Counter()
        for seed, i in product(seeds, range(len(TEST))):
            active = strong = True
            for swap in range(2):
                out, spikes = records[(seed, swap, arm), i]
                t = int(TEST[i]) ^ flip ^ swap
                margin = out[t] - out[1 ^ t]
                diagnostics["hit"] += margin > 0
                diagnostics["silent"] += sum(spikes) == 0
                active &= margin > 0 and spikes[t] > 0
                strong &= margin > 0.01
            diagnostics["active_pair"] += active
            diagnostics["margin_001"] += strong
        if flip:
            print("diagnostic", key, arm, dict(diagnostics))
    hits = metrics['paired']
    require(hits == sum(wins.values()), "different decision counts")
    margin = hits - max(metrics[k] for k in CONTROL)
    n = len(seeds) * len(TEST)
    passed = 10 * hits >= 9 * n and 5 * margin >= n
    print(series, *key, metrics, "input", scores['input', 'paired'][0], "repeat/switch",
          (events[0, 'repeat'], events[0, 'switch']), "new spikes",
          (events[1, 'repeat'], events[1, 'switch']), "no spike", events['silent'],
          "per graph", [wins[s] for s in seeds], "pass", passed, flush=True)
    return passed, hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "continuous")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    root = args.run or args.report
    if args.run:
        root.mkdir(parents=True, exist_ok=False)
        subprocess.run(["cargo", "build", "--release", "--example", "token_binding", "--locked"],
                       cwd=MODEL, check=True)

    def series(name, keys):
        def execute(key):
            path = folder(root, name, key)
            elapsed, peak = measure(path, ["--continuous", name, *map(str, key)])
            (path / "resources.tsv").write_text(f"elapsed_s\tpeak_KiB\n{elapsed:.6f}\t{peak}\n")
        if args.run:
            with ThreadPoolExecutor(args.jobs) as pool:
                list(pool.map(execute, keys))
        require(set((root / name).iterdir()) == {folder(root, name, k) for k in keys},
                "unexpected series directory")
        structures = {}
        for k in keys:
            table = (folder(root, name, k) / "edges.tsv").read_bytes()
            require(structures.setdefault(k[0], table) == table, "test pause changed acquisition")
        return {k: verify(folder(root, name, k), name, k) for k in keys}

    results = series("development", GRID)
    candidates = [k for k in GRID if results[k][0]]
    def rank(key):
        length, loss = 15 * key[0] + 24 * key[1], -results[key][1]
        return (length, loss, key[1]) if candidates else (loss, length, key[1])
    best = min(candidates or GRID, key=rank)
    print("chosen", best, "exploratory", not candidates, flush=True)
    series("confirmation", list(dict.fromkeys([(0, 0), best])))
    usage = [next(rows(p)) for p in root.glob("*/*/resources.tsv")]
    print("elapsed_s sum", sum(float(r["elapsed_s"]) for r in usage),
          "peak_KiB", max(int(r["peak_KiB"]) for r in usage))


if __name__ == "__main__":
    main()
