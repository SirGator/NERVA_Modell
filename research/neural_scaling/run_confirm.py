"""Execute the E12 locked grid once for each independent cohort."""

import argparse
from pathlib import Path

from .fit_models import EVAL
from .metrics import evaluate, read
from .run_screening import paired
from .runner import digest, load, save, stage


def sample(offset):
    return [
        r
        for label, (p, n, d, options) in EVAL.items()
        for r in paired(
            label,
            p,
            n,
            degree=d,
            seeds=range(201 + offset, 217 + offset),
            families=range(31 + offset // 10, 35 + offset // 10),
            **options,
        )
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    root = args.folder
    lock = load(root / "forecasts.json")
    rows = read(root / "matrix/scores.csv")
    if digest(EVAL) != digest(lock["grid"]) or lock["calibration"] != digest(
        [r["output_sha"] for r in rows]
    ):
        parser.error("protocol changed")
    for offset, name in [(0, "confirm"), (100, "replicate")]:
        stage(root / name, sample(offset), args.workers)
        save(root / name / "locked.json", {"sha256": digest(lock)})
        evaluate(root / name)
