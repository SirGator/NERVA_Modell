"""Export one row per network, including both following environments."""

import argparse
import csv
import json
from pathlib import Path
from .trial import ensure


def load(path):
    return json.loads(path.read_bytes())


def table(file, rows):
    with file.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {k: format(v, ".10g") if isinstance(v, float) else v for k, v in row.items()}
            )


def export(main, noise, inputs, shift, slow, out):
    normal = load(main / "scores.json")
    shuffled = load(noise / "scores.json")
    counter = load(inputs / "inputs.json")["rows"]
    for row, ctrl in zip(normal, counter, strict=True):
        ensure(all(row[k] == ctrl[k] for k in ("seed", "mode", "n", "transfer")), "wrong pairing")
    omit = ("details", "seed", "mode", "n", "original", "transfer")
    table(
        out / "access.csv",
        [
            {
                **{k: r[k] for k in ("seed", "mode", "n")},
                **{k: v for k, v in r.items() if k not in omit},
            }
            for r in counter
        ],
    )
    table(
        out / "networks.csv",
        [{k: v for k, v in r.items() if not k.endswith("lesions")} for r in normal + shuffled],
    )
    table(
        out / "worlds.csv",
        load(shift / "stability.json")["rows"] + load(slow / "stability.json")["rows"],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("main", "noise", "inputs", "shift", "slow", "out"):
        p.add_argument(key, type=Path)
    export(**vars(p.parse_args()))
