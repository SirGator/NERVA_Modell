"""Cross-check by finding a nested family of column subsets, with integer bit masks."""

import argparse
from itertools import permutations
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, read
from .evaluate import read as load, write


def chains():
    # All maximal chains of subsets of eight columns.
    def walk(order):
        mask = 0
        yield mask
        for bit in order:
            mask |= 1 << bit
            yield mask

    return np.array([list(walk(order)) for order in permutations(range(8))], dtype=np.uint8)


def minimum_error(required, known, paths):
    # For one chain, each row independently selects its nearest element.
    cost = np.zeros(len(paths), dtype=np.int16)
    for wanted, keep in zip(required, known, strict=True):
        if keep:
            dist = np.array([((i ^ wanted) & keep).bit_count() for i in range(256)], dtype=np.uint8)
            cost += dist[paths].min(axis=1)
    return int(cost.min())


def run(root, report, out):
    reference = load(report / "orders.json")
    paths = chains()
    totals = {}
    for table in reference:
        seed, parity = table["seed"], table["parity"]
        trial = read(root / "pressure" / f"{seed}.json.gz")
        labels = {i: t for i, (_, t) in zip(trial["order"], trial["lessons"], strict=True)}
        rows = sorted({i // 16 for i in labels if (i // 16) % 2 == parity})
        cols = sorted({i % 16 for i in labels if (i // 16) % 2 == parity})
        check(len(rows) == len(cols) == 8, "block size")
        required = [sum(labels[16 * r + c] << j for j, c in enumerate(cols)) for r in rows]
        seen = {}
        for name, result in table["results"].items():
            active = trial["sides"][1][name]["states"][1]["active"]
            known = tuple(
                sum((len(active[16 * r + c]) == 2) << j for j, c in enumerate(cols)) for r in rows
            )
            check(all(len(active[16 * r + c]) in (2, 3) for c in cols for r in rows), "activity")
            if known not in seen:
                seen[known] = minimum_error(required, known, paths)
            err = seen[known]
            check(err == 64 - result["ceiling"], "different optimum")
            totals[name] = totals.get(name, 0) + err
    check(len({(q["seed"], q["parity"]) for q in reference}) == len(reference) == 64, "tables")
    write(out / "independent.json", totals)
    print(totals)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "report", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
