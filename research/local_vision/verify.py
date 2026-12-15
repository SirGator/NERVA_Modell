"""Verify retained signal identities and the paired experiment or compare a new run."""

import argparse
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory

from fixed_vision.analysis import require
from fixed_vision.effects import rows
from neural_scaling import runner as lab
from temporal_access.study import checksum

from .analysis import score
from .diagnose import diagnose
from .effects import report
from .study import HERE, STAGES, design

PUBLISHED = HERE / "results"


def controls():
    hits = {(phase, view): [1, 2] for phase in STAGES for view in ("ref", "test")}
    require(score(hits, "ref", "test")["acquired"] == 0, "already present")
    hits["pre", "ref"] = [0, 0]
    hits["pre", "test"] = [0, 0]
    require(score(hits, "ref", "test")["strict"] == 1, "new retained identity")
    hits["late", "ref"] = [4, 8]
    hits["late", "test"] = [4, 8]
    require(score(hits, "ref", "test")["stable"] == 0, "identity switch")
    hits["late", "test"] = [4, 4]
    require(score(hits, "ref", "test")["late"] == 0, "common activation")


def validate(split, root=None):
    ref = PUBLISHED / "pulse" if split else PUBLISHED
    cases = list(design(split))
    require(lab.load(ref / "manifest.json.gz")["jobs"] == cases, "design changed")
    for row, spec in zip(rows(ref / "runs.csv.gz"), cases, strict=True):
        require(row["id"] == spec["id"], "missing trial")
        if row["arm"] == "frozen":
            require(
                row["initial"] == row["final"] and row["weight_changes"] == "0", "frozen control"
            )
        for stage in ("pre", "rest", "late"):
            require(float(row[stage + "_min_gain"]) == 1, "unrecovered state")
    tables = ["joint.csv", "summary.csv", "effects.csv", "activity.csv", "gates.json"]
    if split:
        tables.append("timing.csv")
    if root is None:
        with TemporaryDirectory() as work:
            folder = Path(work)
            for k in ("trials.csv.gz", "windows.csv.gz"):
                (folder / k).symlink_to(ref / k)
            report(folder)
            diagnose(folder)
            for k in tables:
                require((folder / k).read_bytes() == (ref / k).read_bytes(), "changed result " + k)
        return len(cases)
    for k in tables:
        require((root / k).read_bytes() == (ref / k).read_bytes(), "different table " + k)
    for k in ("runs.csv.gz", "trials.csv.gz", "windows.csv.gz"):
        with gzip.open(root / k, "rb") as a, gzip.open(ref / k, "rb") as b:
            while True:
                block = a.read(65536)
                require(block == b.read(65536), "different native hashes or probes " + k)
                if not block:
                    break
    return {
        "binary": lab.load(root / "manifest.json.gz")["binary"],
        "sessions": len(cases),
        "runs": checksum(ref / "runs.csv.gz"),
        "windows": checksum(ref / "windows.csv.gz"),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--main", type=Path)
    p.add_argument("--pulse", type=Path)
    p.add_argument("--receipt", type=Path)
    args = p.parse_args()
    if bool(args.main) != bool(args.pulse):
        p.error("both replay folders required")
    controls()
    results = {"main": validate(False, args.main), "pulse": validate(True, args.pulse)}
    if args.main and args.receipt:
        lab.save(args.receipt, results)
    print("verified", results)
