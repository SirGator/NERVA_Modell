"""Measure anatomical range with and without matching each receiver's contact budget."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import subprocess

from audit import require, rows, structures
from four import ARMS, audit
from placement import HERE, MODEL, measure

NATIVE = (250, "open")
STUDY = list(product((375, 500, 1000), ("open", "matched")))


def folder(root, series, key):
    if series == "development" and key == NATIVE:
        return HERE / "four" / series / "8-50"
    return root / series / f"{key[0]}-{key[1]}"


def verify(root, series, keys):
    seeds = range(15071, 15081) if series == "development" else range(15101, 15121)
    reference = folder(root, series, NATIVE)
    old_ports, old_contacts = structures(reference, seeds, ARMS, 8, 4)
    baseline = [r for r in rows(reference / "results.tsv") if r["arm"] == "base"]
    require(set((root / series).iterdir()) == {folder(root, series, k) for k in keys
                                                if k != NATIVE or series != "development"},
            "unexpected trials")
    results = {}
    for key in keys:
        d = folder(root, series, key)
        ports, contacts = structures(d, seeds, ARMS, 8, 4)
        require(ports == old_ports, "changed port assignments")
        if key[1] == "matched":
            require(contacts == old_contacts, "receiver, round or contact budget changed")
        else:
            for tag in contacts:
                for a, b in zip(old_contacts[tag], contacts[tag], strict=True):
                    require(set(a) <= set(b), "larger candidate radius removed available sources")
        require([r for r in rows(d / "results.tsv") if r["arm"] == "base"] == baseline,
                "passive observation changed a control")
        graph = {}
        print("radius", *key)
        n = audit(d, series, (8, 50), by_graph=graph)
        results[key] = graph
        require(set(graph) == set(seeds) and sum(graph.values()) == n, "inconsistent graph scores")
    return results


def execute(root, series, keys, jobs):
    def run(key):
        path = folder(root, series, key)
        t, peak = measure(path, ["--four", "--radius", str(key[0] / 1000), key[1],
                                  series, "8", "50"])
        (path / "resources.tsv").write_text(f"elapsed_s\tpeak_KiB\n{t:.6f}\t{peak}\n")
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(run, keys))


def study(root, jobs=0, confirm_only=False):
    if jobs and not confirm_only:
        execute(root, "development", STUDY, jobs)
    scores = verify(root, "development", [NATIVE, *STUDY])
    selected = {}
    for budget in ("open", "matched"):
        eligible = [k for k in scores if k == NATIVE or k[1] == budget]
        selected[budget] = min(eligible, key=lambda k: (-sum(scores[k].values()), k[0]))
    print("chosen", selected, flush=True)
    keys = list(dict.fromkeys([NATIVE, *selected.values()]))
    if jobs:
        execute(root, "reach", keys, jobs)
    final = verify(root, "reach", keys)
    for budget, k in selected.items():
        gain = [final[k][i] - n for i, n in final[NATIVE].items()]
        wins = sum(d > 0 for d in gain)
        print(budget, k, "gain", sum(gain), "of 960", "wins", wins,
              "effect", wins >= 15 and sum(gain) >= 96)
    usage = [next(rows(p)) for p in root.glob("*/*/resources.tsv")]
    require(len(usage) == len(STUDY) + len(keys), "incomplete resource data")
    print("elapsed_s sum", sum(float(r["elapsed_s"]) for r in usage),
          "peak_KiB", max(int(r["peak_KiB"]) for r in usage))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "radius")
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
