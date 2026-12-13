"""Report EFR-01 in paired seed blocks, never treating neurons as replications."""

import argparse
import csv
from itertools import product
import json
from pathlib import Path
import numpy as np

from .trial import MODES, SEEDS, SIZES, dump, ensure


def paired(values):
    values = np.asarray(values, dtype=float)
    ensure(values.shape == (len(SEEDS),) and np.isfinite(values).all(), "paired data")
    resamples = np.random.default_rng(4137).choice(values, (4000, len(values)))
    signs = np.asarray(list(product((-1, 1), repeat=len(values))))
    null = (signs * values).mean(axis=1)
    return dict(
        mean=float(values.mean()),
        seeds=values.tolist(),
        interval=np.percentile(resamples.mean(axis=1), [2.5, 97.5]).tolist(),
        p=float((np.abs(null) >= abs(values.mean()) - 1e-12).mean()),
    )


def load(path, independent):
    rows = json.loads((path / "scores.json").read_bytes())
    indexed = {(x["seed"], x["n"], x["mode"]): x for x in rows}
    ensure(len(indexed) == len(rows) and set(indexed) == set(product(SEEDS, SIZES, MODES)), "grid")
    ensure(all(x["independent"] is independent for x in rows), "wrong condition")
    return indexed


def mean_row(records):
    result = {
        k: float(np.mean([r[k] for r in records]))
        for k in records[0]
        if k not in ("seed", "mode", "n", "independent") and not k.endswith("lesions")
    }
    details = [t for r in records for t in r["lesions"]]
    for k in ("activity_gap", "degree_gap", "size", "target_loss", "control_loss"):
        result["abs_" + k if k.endswith("gap") else k] = (
            float(np.mean([abs(t[k]) if k.endswith("gap") else t[k] for t in details]))
            if details
            else 0.0
        )
    return result


def compare(first, second, f, s, metric):
    return paired(
        [
            np.mean([first[seed, n, f][metric] - second[seed, n, s][metric] for n in SIZES])
            for seed in SEEDS
        ]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("normal", type=Path)
    parser.add_argument("independent", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    normal, null = load(args.normal, False), load(args.independent, True)
    for k in normal:
        if k[2] == "A":
            ensure(dict(normal[k], independent=True) == null[k], "baseline shift")
    means = []
    for condition, source in [("intact", normal), ("shuffled", null)]:
        for size in (*SIZES, 0):
            for m in MODES:
                records = [r for (_, n, mode), r in source.items() if m == mode and size in (0, n)]
                means.append(dict(condition=condition, n=size, mode=m, **mean_row(records)))
    with (args.out / "summary.csv").open("x", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=means[0].keys())
        writer.writeheader()
        writer.writerows(means)
    stats = {"primary": compare(normal, normal, "D", "A", "effect")}
    for m in MODES:
        stats[m + "_shuffled"] = compare(normal, null, m, m, "effect")
        stats[m + "_transfer"] = compare(normal, normal, m, "A", "transfer")
        stats[m + "_direct"] = paired(
            [
                np.mean(
                    [normal[seed, n, m]["transfer"] - normal[seed, n, m]["direct"] for n in SIZES]
                )
                for seed in SEEDS
            ]
        )
        stats[m + "_cross"] = paired(
            [np.mean([normal[seed, n, m]["interaction"] for n in SIZES]) for seed in SEEDS]
        )
    with (args.out / "contrasts.json").open("xb") as file:
        file.write(dump(stats))


if __name__ == "__main__":
    main()
