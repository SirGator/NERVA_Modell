"""Compare equal exposure counts with old and new visual questions at different intervals."""

from itertools import product

from .cohort import run
from .question_layout import designs as layouts
from .question_memory import SEEDS, capture, check, report
from .question_rates import REVISION, variant

STEPS = (1, 4, 12, 24, 48, 96)
RATES = ("source", "reverse")
ORDERS = ("original", "flip")


def settings(profile, order):
    if profile == "reverse":
        return variant(profile, order == "flip")
    return layouts()["legacy-" + order]


def designs():
    plans = {}
    for profile, order in product(RATES, ORDERS):
        base = settings(profile, order)
        key = profile + "-" + order + "-"
        plans[key + "short"] = base
        plans[key + "long"] = base | {"program": "SSNNNNNN"}
        for n in STEPS:
            for name, d in (("old", -1), ("new", 1)):
                plans[key + name + str(n)] = base | {"program": "SSNNNNSS", "spacing": d * n}
    return plans


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
