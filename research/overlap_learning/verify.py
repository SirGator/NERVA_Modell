"""Recompute all deterministic tables or replay the two main validation series."""

import argparse
import gzip
from pathlib import Path

from neural_scaling import runner as lab

from .study import HERE, check


def verify(work, main):
    original = HERE / "results"
    new = work / "results"
    if main:
        targets = [p for d in ("bridge", "one", "two") for p in (original / d).glob("*.csv.gz")]
    else:
        targets = [p for p in original.rglob("*") if p.is_file()]
    checked = 0
    for p in targets:
        if p.name in ("manifest.json.gz", "resources.csv.gz"):
            continue
        newfile = new / p.relative_to(original)
        if p.suffix == ".gz":
            check(gzip.decompress(newfile.read_bytes()) == gzip.decompress(p.read_bytes()), p.name)
        else:
            check(newfile.read_bytes() == p.read_bytes(), p.name)
        checked += 1
    print("LR-0082", checked, "deterministic tables identical")
    if not main:
        check(lab.load(new / "gates.json") == lab.load(original / "gates.json"), "gates")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("--main", action="store_true")
    args = p.parse_args()
    verify(args.work, args.main)
