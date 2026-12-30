"""Confirm the prediction of an absent selection on 36 independent initializations."""

from math import comb

from sensory_organization.estimates import estimate

from .regulation import (
    REVISION,
    capture,
    check_family,
    describe,
    original,
    regulated,
    run,
)
from .regulation import designs as exploration

SEEDS = list(range(30600, 30636))
CONTROLS = ("inactive", "retuned", "late")
MARGIN = 0.05
ALPHA = 0.05 / len(CONTROLS)


def designs():
    initial = exploration()
    keys = (
        "original",
        "retuned",
        "predict",
        "inactive",
        "locked",
        "unpaired",
        "same",
        "late",
        "weak",
        "common",
        "no_lateral",
        "both",
    )
    return {key: initial[key] for key in keys} | {
        "before": regulated(delay=49),
        "after": regulated(delay=51),
        "threshold": original(threshold=1.12),
    }


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected control, study size or random initialization")
    x["comparisons"] = {}
    for control in CONTROLS:
        gain = [
            s["predict"]["joint"]["full"] - s[control]["joint"]["full"]
            for s in x["starts"].values()
        ]
        above = sum(x > MARGIN for x in gain)
        n = len(SEEDS)
        probability = sum(comb(n, k) for k in range(above, n + 1)) / 2**n
        x["comparisons"][control] = estimate(gain, 1 - ALPHA) | {
            "above_margin": above,
            "tail": probability,
        }
    return x


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check_family)
