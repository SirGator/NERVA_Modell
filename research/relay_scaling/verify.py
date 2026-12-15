"""Audit forecast allocations and byte-independent deterministic replay."""

import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from fixed_vision.analysis import require
from fixed_vision.effects import rows
from neural_scaling import runner as lab
from selectivity.tables import write
from temporal_access.study import checksum

from .analyze import tabulate
from .design import RESULTS, designs
from .study import sessions


def verify(raw):
    with TemporaryDirectory() as work:
        root = Path(work)
        write(root / "predictions.csv", list(designs()))
        by_shape = defaultdict(list)
        count = 0
        for r, spec in zip(rows(RESULTS / "runs.csv.gz"), sessions(), strict=True):
            require(all(str(v) == r[k] for k, v in spec.items()), "changed design")
            row = {
                k: int(v)
                if k
                not in (
                    "id",
                    "role",
                    "exponent",
                    "graph",
                    "sites",
                    "current",
                    "request_sha",
                    "output_sha",
                )
                else v
                for k, v in r.items()
            }
            by_shape[row["n"], row["relay"]].append(row)
            count += 1
        tables = tabulate(by_shape)
        for k, table in zip(("summary.csv", "effects.csv", "gates.csv"), tables, strict=True):
            write(root / k, table)
        for file in ("summary.csv", "effects.csv", "gates.csv", "predictions.csv"):
            require((root / file).read_bytes() == (RESULTS / file).read_bytes(), file)
        print("predictions, outcomes, effects", count)
    if raw:
        for name in ("runs.csv.gz", "windows.csv.gz"):
            require(list(rows(raw / name)) == list(rows(RESULTS / name)), name)
        print("all native hashes and probe tables match")
    return count


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--replay", type=Path)
    p.add_argument("--receipt", type=Path)
    opts = p.parse_args()
    size = verify(opts.replay)
    if opts.receipt and opts.replay:
        m = lab.load(opts.replay / "manifest.json.gz")
        lab.save(
            opts.receipt,
            {
                "sessions": size,
                "binary": m["binary"],
                "projection": m["projection"],
                "runs": checksum(RESULTS / "runs.csv.gz"),
                "windows": checksum(RESULTS / "windows.csv.gz"),
            },
        )
