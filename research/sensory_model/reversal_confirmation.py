"""Confirm reversal under an inhibitory collateral at fixed and shifted delays."""

from math import comb

from sensory_organization.estimates import estimate
from sensory_organization.forecast_search import run

from .reversal import REVISION, capture, check, describe
from .reversal import designs as search

SEEDS = list(range(30740, 30764))
CONTROLS = ("support", "guard", "after")
ALPHA = 0.05 / len(CONTROLS)


def designs():
    pool = search()
    return {
        k: pool[k]
        for k in (
            "both",
            "neutral",
            "support",
            "guard",
            "before",
            "after",
            "free",
            "sparse",
            "original",
            "return",
        )
    }


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected reversal cohort")
    x["comparisons"] = {}
    for k in CONTROLS:
        gains = [s["both"]["reversed"] - s[k]["reversed"] for s in x["starts"].values()]
        wins = sum(d > 0.25 for d in gains)
        n = len(gains)
        x["comparisons"][k] = estimate(gains, 1 - ALPHA) | {
            "above_margin": wins,
            "tail": sum(comb(n, j) for j in range(wins, n + 1)) / 2**n,
        }
    return x


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
