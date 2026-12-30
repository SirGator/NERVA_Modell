"""Confirm temporal alignment across independent offsets and dispersed retinal input."""

from math import comb

from sensory_organization.estimates import estimate
from sensory_organization.forecast_search import run

from .pacing import CLOCK, REVISION, capture, check, describe, variant

SEEDS = list(range(30930, 30954))
MODES = ("nominal", "offset", "scatter")
CONTROLS = ("direct", "brief")
ALPHA = 0.05 / 4


def designs():
    return {
        "direct": variant(None, MODES),
        "buffer": variant(CLOCK, MODES),
        "brief": variant(CLOCK | {"integration": 420.0}, MODES),
    }


def comparisons(starts):
    out = {}
    for mode in MODES[1:]:
        for control in CONTROLS:
            gain = [s["buffer"][mode]["full"] - s[control][mode]["full"] for s in starts.values()]
            n = len(gain)
            wins = sum(y > 0.5 + 1e-12 for y in gain)
            out[f"{mode}-{control}"] = estimate(gain, 1 - ALPHA) | {
                "above_margin": wins,
                "tail": sum(comb(n, k) for k in range(wins, n + 1)) / 2**n,
            }
    return out


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected visual cohorts")
    return x | {"comparisons": comparisons(x["starts"])}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
