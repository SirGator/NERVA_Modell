"""Report per-network measurements and paired seed contrasts for regional recall."""

import argparse
import csv
from itertools import product
import json
from pathlib import Path
import numpy as np
from regionalization.trial import ensure, dump
from regionalization.report import paired
from .trial import SIZES, SEEDS, MODES, DELAYS, DRIVES
from .calibrate import SEEDS as LATER, LAYOUTS, DELAYS as TIMES
from .intervene import DRAWS

GROUPS = ("graph", "permuted", "receptor")
CUTS = ("early_inner", "early_outer", "late_inner", "late_outer")


def reduce_cuts(row, g):
    details = [t for t in row["details"] if t["grouping"] == g]
    ensure([r["draw"] for r in details] == list(range(DRAWS)), "missing draw")
    record = {k: row[k] for k in ("seed", "n", "mode", "modularity", "groups", "full_swap")}
    record.update(grouping=g, hits=row["base"]["hits"], quartets=row["base"]["quartets"])
    for k in ("agreement", "inside", "contacts"):
        record[k] = float(np.mean([r[k] for r in details]))
    for tag in CUTS:
        for field in ("hits", "changed", "alternative", "quartets"):
            record[f"{tag}_{field}"] = float(np.mean([r[tag][field] for r in details]))
    a, b, c, d = (record[k + "_hits"] for k in CUTS)
    record["early"] = (b - a) / 128
    record["late"] = (c - d) / 128
    record["joint"] = min(record["early"], record["late"])
    return record


def contrast(rows, key, starts, left, right):
    def measure(filter):
        chosen = [r for r in rows if all(r[k] == v for k, v in filter.items())]
        index = {(r["seed"], r["n"]): r[key] for r in chosen}
        ensure(
            len(chosen) == len(index) and set(index) == set(product(starts, SIZES)),
            "pairing mismatch",
        )
        return np.array([np.mean([index[s, n] for n in SIZES]) for s in starts])

    return paired(measure(left) - measure(right))


def summarize(short, long):
    base = [a for r in short for a in r["baselines"]]
    cuts = [reduce_cuts(r, g) for r in short for g in GROUPS]

    def grid(rows, keys, axes):
        ids = {tuple(r[k] for k in keys) for r in rows}
        ensure(len(rows) == len(ids) and ids == set(product(*axes)), "incomplete measurement")

    grid(
        base,
        ("seed", "n", "mode", "drive", "delay", "lesson"),
        (SEEDS, SIZES, MODES, DRIVES, DELAYS, ("held", "full")),
    )
    grid(cuts, ("seed", "n", "mode", "grouping"), (SEEDS, SIZES, MODES, GROUPS))
    grid(long, ("seed", "n", "mode", "delay", "layout"), (LATER, SIZES, MODES, TIMES, LAYOUTS))
    stats = {}
    for key in ("joint", "early", "late"):
        stats["B_A_" + key] = contrast(
            cuts, key, SEEDS, dict(mode="B", grouping="graph"), dict(mode="A", grouping="graph")
        )
        for g in GROUPS[1:]:
            stats["B_" + g + "_" + key] = contrast(
                cuts, key, SEEDS, dict(mode="B", grouping="graph"), dict(mode="B", grouping=g)
            )
    for k in ("hits", "quartets"):
        opts = dict(drive="coincide", delay=1, lesson="held")
        stats["B_A_" + k] = contrast(base, k, SEEDS, dict(mode="B", **opts), dict(mode="A", **opts))
        for mode, ctrl in product(MODES, ("constant", "original", "permuted")):
            stats[f"{mode}_local_{ctrl}_{k}"] = contrast(
                long,
                k,
                LATER,
                dict(mode=mode, layout="local", delay=16),
                dict(mode=mode, layout=ctrl, delay=16),
            )
    return dict(baseline=base, controls=cuts, delay=long), stats


def export(short, long, out):
    normal = json.loads((short / "recall.json").read_bytes())
    control = json.loads((long / "long.json").read_bytes())
    tables, stats = summarize(normal, control)
    for name, rows in tables.items():
        with (out / (name + ".csv")).open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {k: format(v, ".10g") if isinstance(v, float) else v for k, v in row.items()}
                )
    with (out / "stats.json").open("xb") as file:
        file.write(dump(stats))
    with (out / "scores.txt").open("x") as f:
        for r in normal:
            raw = np.asarray(r["scores"])
            keys = r["key"]
            print(
                r["seed"],
                r["n"],
                MODES.index(r["mode"]),
                r["base"]["hits"],
                r["base"]["quartets"],
                file=f,
            )
            for i in range(0, 128, 4):
                a, b, c, d = keys[i : i + 4]
                ensure(a != b and a == d and b == c, "incorrect quartet")
                print(a, b, *raw[i : i + 4].ravel(), file=f)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("short", "long", "out"):
        p.add_argument(key, type=Path)
    export(**vars(p.parse_args()))
