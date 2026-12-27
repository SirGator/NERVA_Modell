"""Balance full successes against full failures when varying contact strengths."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import subprocess

from audit import require, rows
from four import audit
from placement import HERE, MODEL, measure

BASE = (8, 2000)
GRID = list(product((8, 16, 32), (500, 750, 1000, 1500, 2000)))
STUDY = [k for k in GRID if k != BASE]


def folder(root, series, key):
    if series == "development" and key == BASE:
        return HERE / "radius" / series / "1000-open"
    return root / series / f"{key[0]}-{key[1]}"


def verify(root, series, keys):
    reference = folder(root, series, BASE)
    baseline = [r for r in rows(reference / "results.tsv") if r["arm"] == "base"]
    require(set((root / series).iterdir()) == {folder(root, series, k) for k in keys
                                                if k != BASE or series != "development"},
            "unexpected trials")
    results, edges = {}, {}
    for key in keys:
        d = folder(root, series, key)
        table = list(rows(d / "edges.tsv"))
        require(edges.setdefault(key[0], table) == table, "contact paths depended on birth weights")
        require([r for r in rows(d / "results.tsv") if r["arm"] == "base"] == baseline,
                "passive observation changed a control")
        graph = Counter()
        print("strength", *key)
        audit(d, series, (key[0], 50), net_score=graph)
        singles = graph.pop("single")
        print("score", *key, sum(graph.values()), singles)
        results[key] = (sum(graph.values()), singles, graph)
    for table in edges.values():
        for base, new in zip(edges[8], table, strict=True):
            require(all(base[k] == new[k] for k in ("seed", "swap", "arm", "ports")),
                    "port assignment changed")
            require(base["contacts_per_round"].split("/") ==
                    new["contacts_per_round"].split("/")[:8], "prefix of graph changed")
    return results


def execute(root, series, keys, jobs):
    def run(key):
        path = folder(root, series, key)
        t, peak = measure(path, ["--four", "--strength", str(key[1] / 1000),
                                  series, str(key[0]), "50"])
        (path / "resources.tsv").write_text(f"elapsed_s\tpeak_KiB\n{t:.6f}\t{peak}\n")
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(run, keys))


def study(root, jobs=0, confirm_only=False):
    if jobs and not confirm_only:
        execute(root, "development", STUDY, jobs)
    scores = verify(root, "development", GRID)
    selected = min(GRID, key=lambda k: (-scores[k][0], -scores[k][1], k[0], k[1]))
    print("chosen", selected, flush=True)
    keys = list(dict.fromkeys([BASE, selected]))
    if jobs:
        execute(root, "strength", keys, jobs)
    final = verify(root, "strength", keys)
    total, singles, graph = final[selected]
    baseline, hits, ref = final[BASE]
    wins = sum(graph[i] > ref[i] for i in range(15121, 15141))
    print("gain", total - baseline, "wins", wins, "extra correct", singles - hits,
          "effect", total - baseline >= 96 and wins >= 15 and singles > hits)
    usage = [next(rows(p)) for p in root.glob("*/*/resources.tsv")]
    require(len(usage) == len(STUDY) + len(keys), "incomplete resource data")
    print("elapsed_s sum", sum(float(r["elapsed_s"]) for r in usage),
          "peak_KiB", max(int(r["peak_KiB"]) for r in usage))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "strength")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    if args.run:
        require(args.jobs > 0, "invalid parallelism")
        args.run.mkdir(parents=True, exist_ok=False)
        subprocess.run(["cargo", "build", "--release", "--example", "token_binding", "--locked"],
                       cwd=MODEL, check=True)
    study(args.run or args.report, args.jobs if args.run else 0)


if __name__ == "__main__":
    main()
