"""Exploratory E09c transition times. Read only the original paired training branches."""

import argparse
from pathlib import Path

from neural_scaling.metrics import csv_write, read
from neural_scaling.runner import digest, load


def extract(folder, out):
    expected = {r["id"]: r["output_sha"] for r in read(out / "pairing_runs.csv.gz")}
    for trial in read(out / "pairing_trials.csv.gz"):
        if trial["arm"] != "paired":
            continue
        key = f"paired-{trial['seed']}-{trial['first']}"
        record = load(folder / (key + ".json.gz"))
        if digest(record["output"]) != expected[key]:
            raise ValueError(f"mismatched trajectory {key}")
        previous = None
        for tag, event in zip(record["tags"], record["output"], strict=True):
            stage, block, k = tag
            weights = event["weights"]
            if stage == "train":
                d = int(trial["first"]) ^ block
                hits = [[t, j] for t, j in event["spikes"] if j >= 2]
                yield {
                    "id": key,
                    "block": block,
                    "presentation": k + 1,
                    "direction": d,
                    "before": sum(previous[2 * d : 2 * d + 2]),
                    "after": sum(weights[2 * d : 2 * d + 2]),
                    "other_changed": int(previous[2 - 2 * d : 4 - 2 * d] != weights[2 - 2 * d : 4 - 2 * d]),
                    "output_spikes": len(hits),
                    "first_us": hits[0][0] if hits else None,
                    "first_cell": hits[0][1] if hits else None,
                }
            previous = weights


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    csv_write(args.out / "trajectory.csv.gz", extract(args.folder, args.out))
