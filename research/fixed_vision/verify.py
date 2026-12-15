"""Cross-check an archived or freshly replayed trial bank against exact deterministic outputs."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from neural_scaling import runner as lab
from temporal_access.study import checksum

from .analysis import analyze, require, separate
from .effects import report, rows
from .study import HERE, design

PUBLISHED = HERE / "results"


def validate(root, trial):
    expected = PUBLISHED / trial
    with TemporaryDirectory() as work:
        new = Path(work) / "recomputed"
        analyze(root, new)
        report(new)
        for file in (
            "windows.csv.gz",
            "trials.csv.gz",
            "cuts.csv.gz",
            "sessions.csv.gz",
            "summary.csv",
            "effects.csv",
            "novelty.csv",
            "gates.json",
        ):
            same = (
                list(rows(new / file)) == list(rows(expected / file))
                if file.endswith(".gz")
                else (new / file).read_bytes() == (expected / file).read_bytes()
            )
            require(same, "different output in " + file)
    return {
        "binary": lab.load(root / "manifest.json.gz")["binary"],
        "sessions": len(list(design(trial == "load"))),
        "output": checksum(expected / "sessions.csv.gz"),
    }


def audit():
    require(not separate((0, 0), (0, 0))["passed"], "silence")
    require(not separate((1, 2), (3, 3))["passed"], "collision")
    require(not separate((1, 2), (2, 1))["passed"], "reversal")
    require(not separate((3, 12), (5, 10))["passed"], "tie")
    require(separate((7, 25), (2, 8))["passed"], "positive witness")
    for trial in ("main", "load"):
        path = PUBLISHED / trial
        require(
            [r["id"] for r in rows(path / "sessions.csv.gz")]
            == [r["id"] for r in design(trial == "load")],
            "unknown sessions",
        )
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            for name in ("sessions.csv.gz", "trials.csv.gz"):
                (out / name).symlink_to(path / name)
            report(out)
            for name in ("summary.csv", "effects.csv", "novelty.csv", "gates.json"):
                require(
                    (out / name).read_bytes() == (path / name).read_bytes(), "changed table " + name
                )
    require(
        all(checksum(HERE / k) == v for k, v in lab.load(PUBLISHED / "files.json").items()),
        "inventory",
    )
    print("Fixed Vision tables and checksums verified")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--main", type=Path)
    p.add_argument("--load", type=Path)
    p.add_argument("--receipt", type=Path)
    opts = p.parse_args()
    if opts.main or opts.load:
        if not (opts.main and opts.load):
            p.error("provide both raw directories")
        result = {k: validate(root, k) for k, root in (("main", opts.main), ("load", opts.load))}
        if opts.receipt:
            lab.save(opts.receipt, result)
        print(result)
    else:
        audit()
