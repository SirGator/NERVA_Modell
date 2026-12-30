"""Measure the same four settings with every possible group of four demonstrated signs."""

from statistics import mean

from sensory_organization.forecast_search import run
from sensory_organization.trials import NOVEL

from .selectivity import REVISION, SIGNS, capture, check, describe, letters
from .selectivity_confirmation import designs

SEEDS = list(range(30840, 30910))


def report(rows):
    x = describe(rows)
    assignments = {str(s): letters(s, {"rotation": SEEDS[0]}) for s in SEEDS}
    if list(x["starts"]) != list(assignments) or len(set(assignments.values())) != 35:
        raise ValueError("missing sign assignment")
    x["assignments"] = assignments
    x["roles"] = {}
    for k in x["means"]:
        x["roles"][k] = {}
        for c in SIGNS:
            x["roles"][k][c] = {
                name: mean(
                    x["by_sign"][n][k][v + "-" + c] / 28
                    for v in NOVEL
                    for n, keys in assignments.items()
                    if (c in keys) == taught
                )
                for name, taught in (("familiar", True), ("novel", False))
            }
    return x


if __name__ == "__main__":
    run(SEEDS, designs(SEEDS[0]), report, REVISION, capture, check)
