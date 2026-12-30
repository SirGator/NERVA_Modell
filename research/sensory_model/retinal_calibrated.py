"""Run the five chosen motor thresholds natively on the original calibration material."""

from pathlib import Path

from sensory_organization.trials import read

from .cohort import run
from .glyph_field import REVISION
from .glyph_roles import CALIBRATION, calibration
from .retinal_roles import SEEDS, capture, check
from .retinal_roles import report as summarize
from .selectivity import mode
from .spatial import LAYOUTS


def designs():
    levels = calibration()
    return {
        k: mode(levels[k]["low"], levels[k]["high"], rotation=SEEDS[0]) | {"retina": k}
        for k in LAYOUTS
    }


def report(rows):
    x = summarize(rows)
    estimates = read(CALIBRATION)
    baseline = read(Path(__file__).parent / "results" / "retinal-roles-estimates.json.gz")
    deviations = {}
    for k in LAYOUTS:
        level = str(round(estimates["selected"][k]["low"] * 1000))
        data = {}
        for seed, group in x["starts"].items():
            before = baseline["starts"][seed][k]
            planned = estimates["starts"][k][seed][level]
            if any(group[k][m] != before[m] for m in before if m.endswith("_exact")):
                raise ValueError("the threshold changed an upstream selection")
            change = {
                m: group[k][m] - planned[m]
                for m in planned
                if abs(group[k][m] - planned[m]) > 1e-12
            }
            if change:
                data[seed] = change
        deviations[k] = data
    return x | {"deviations": deviations}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
