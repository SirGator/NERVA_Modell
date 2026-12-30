"""Independently recount the registered history, region and transfer comparisons."""

from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.trials import read

from .audit_question_shift import ROOT, counts
from .audit_question_shift import audit as replay
from .cohort import records

SEEDS = range(31530, 31554)
GRID = {"target": [(0, 0), (0, 55), (55, 0), (0, 65)]}


def thresholds(x):
    def cases(n, k):
        return x["counts"][str(n)]["target-" + k]["returned"]

    def novel(n):
        group = x["starts"][str(n)]
        result = 0
        for order in ("original", "flip"):
            a = group[f"target-{order}-previous"]
            b = group[f"target-{order}-opposite"]
            for i in range(9):
                result += counts(a, b, "g0p55", "transfer", i)["returned"]
        return result

    def tally(series, denominator, minimum, required):
        positive = len([v for v in series if v >= 1])
        return {
            "gain": sum(series),
            "cases": denominator,
            "wins": positive,
            "passed": sum(series) >= minimum and positive >= required,
        }

    main = [cases(n, "g0p55") for n in SEEDS]
    controls = {}
    for k in ("g0p65", "g55p0"):
        gaps = [cases(n, "g0p55") - cases(n, k) for n in SEEDS]
        controls[k] = tally(gaps, 864, 44, 12)
    expected = {
        "recall": tally(main, 864, 87, 16),
        "specificity": {
            "comparisons": controls,
            "passed": controls["g0p65"]["passed"] and controls["g55p0"]["passed"],
        },
        "transfer": tally([novel(n) for n in SEEDS], 432, 44, 12),
    }
    if expected != x["decisions"]:
        raise ValueError("different outcomes of the registered threshold probes")


def audit(rows, x, raster):
    result = replay(rows, x, raster, grid=GRID, seeds=SEEDS)
    thresholds(x)
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(ROOT / "glyph-field.jsonl.xz")))
