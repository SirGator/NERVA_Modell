"""Exploratory follow-up to the silent motor probes and time advantage."""

import argparse
from pathlib import Path
from statistics import median

from .metrics import evaluate
from .run_screening import paired
from .runner import LAB, base, load, meter, stage


def design():
    def group(tag, d, w, arm):
        return paired(
            f"{tag}-{arm}",
            2,
            512,
            arm=arm,
            seeds=range(601, 609),
            families=(61, 62, 63),
            degree=d,
            weight=w,
        )

    out = []
    for arm in ("full", "frozen", "eye", "tissue", "shuffle", "swap"):
        out += group("time", 24, 0.43, arm)
    for d in (16, 32):
        for weight in (0.95, 1.0):
            for arm in ("full", "frozen", "swap", "unpaired"):
                out += group(f"d{d}w{int(100 * weight)}", d, weight, arm)
    return out


def width():
    from sensory_field.inputs import read as old

    data = old(LAB / "sensory_field/results/still.json.gz")[1]
    packets = [data[v, k] for v in ("base", "zoom") for k in "imcxwg"]
    scale = 1 / median(t for s in (51, 52) for t in meter(base(8, 512, s, port=128), packets))
    return [
        spec
        for arm in ("full", "frozen", "tissue", "eye")
        for spec in paired(
            "wide-" + arm,
            8,
            512,
            arm=arm,
            factor=scale,
            port=128,
            schedule={"context": True},
            seeds=range(501, 507),
            families=(71, 72, 73, 74),
        )
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("bank", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    for name, specs, bank in [("width", width(), load(args.bank)), ("diagnosis", design(), None)]:
        stage(args.folder / name, specs, args.workers, bank)
        evaluate(args.folder / name, bank)
