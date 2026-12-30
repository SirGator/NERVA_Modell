"""Prespecified comparison of outgoing and incoming competition on the original letters."""

from math import comb

from sensory_organization.estimates import estimate
from sensory_organization.forecast_search import run

from .selectivity import REVISION, capture, check, describe, mode

SEEDS = list(range(30816, 30840))
ALPHA = 0.05 / 3
COMPARISONS = (
    ("strict", "balanced", 0.03),
    ("incoming", "balanced", 0.03),
    ("original", "familiar", -0.02),
)


def designs(rotation=None):
    matched = mode(0.042, 0.09, rotation=rotation)
    matched["retrieval"] = {"motor": 0.125}
    return {
        "original": mode(rotation=rotation),
        "strict": mode(0.225, 0.37, rotation=rotation),
        "output": mode(0.042, 0.09, 0.05, rotation=rotation),
        "incoming": matched,
    }


def comparison(starts):
    result = {}
    for control, metric, margin in COMPARISONS:
        gains = [s["output"][metric] - s[control][metric] for s in starts.values()]
        wins = sum(g > margin + 1e-12 for g in gains)
        n = len(gains)
        result[control] = estimate(gains, 1 - ALPHA) | {
            "above_margin": wins,
            "tail": sum(comb(n, k) for k in range(wins, n + 1)) / 2**n,
        }
    return result


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected visual cohorts")
    return x | {"comparisons": comparison(x["starts"])}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
