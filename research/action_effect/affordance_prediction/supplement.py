"""Reproduce the prospectively qualified signed-support panel."""

import argparse
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from . import study

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "results/qualified.json.gz"
SUMMARY = HERE / "results/qualified_summary.json"
ORIGINAL = HERE / "results/observations.json.gz"


def measure(binary):
    registration = {path.name: checksum(path) for path in (Path(__file__), HERE / "QUALIFIED_PANEL.md")}
    document = study.measure(binary)
    require(registration == {path.name: checksum(path) for path in (Path(__file__), HERE / "QUALIFIED_PANEL.md")},
            "qualified panel registration changed")
    return {**document, "qualified_sources": registration}


def summarize(bundle, original):
    first = study.summarize(bundle)
    combined = {}
    for arm in study.ARMS:
        original_rows = [row for row in original["rows"] if row["panel"] == 0 and row["arm"] == arm]
        require(len(original_rows) == 3, "missing preregistered original panel")
        base = first["totals"][arm]
        combined[arm] = {
            "after": base["after"] + sum(row["after"]["complete"] for row in original_rows),
            "before": base["before"] + sum(row["before"]["complete"] for row in original_rows),
            "exact": base["exact"] + sum(row["after"]["exact"] for row in original_rows),
            "informative": base["informative"] + sum(row["reference_informative"] for row in original_rows),
        }
    positive = combined["chronological"]["after"]
    qualified = first["totals"]["chronological"]["after"] >= 2
    gate = qualified and positive >= 4 and all(combined[arm]["before"] <= 1 for arm in combined)
    gate &= all(combined[arm]["after"] <= 1 and positive >= combined[arm]["after"] + 3 for arm in study.ARMS[1:])
    return {"passed": gate, "qualified": first["totals"], "combined": combined, "rows": first["rows"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("record", "verify", "replay"))
    parser.add_argument("--binary", type=Path, default=study.BINARY)
    options = parser.parse_args()
    original = runner.load(ORIGINAL)
    original_summary = study.summarize(original)
    study.PANELS = (("3", "1/2"),)
    study.KEYS = ("up", "ret")
    study.SEEDS = (95131, 95132, 95133)
    if options.op == "record":
        require(not ARCHIVE.exists() and not SUMMARY.exists(), "preserve original qualified panel")
        archive = measure(options.binary.resolve())
        summary = summarize(archive, original_summary)
        runner.save(ARCHIVE, archive)
        runner.save(SUMMARY, summary)
    else:
        archive = runner.load(ARCHIVE)
        summary = summarize(archive, original_summary)
        require(summary == runner.load(SUMMARY), "qualified summary changed")
        if options.op == "replay":
            replay = measure(options.binary.resolve())
            keys = ("sources", "histories", "qualified_sources")
            require(all(replay[key] == archive[key] for key in keys), "native qualified replay differs")
    print(summary["passed"], summary["combined"])


if __name__ == "__main__":
    main()
