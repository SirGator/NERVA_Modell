"""Confirm recovery on a copy and preservation by limiting incoming magnitudes during learning."""

from math import comb

from sensory_organization.estimates import estimate
from sensory_organization.forecast_search import run

from .omission import outcomes
from .retention import REVISION, capture, check, condition, describe
from .retention import designs as search

SEEDS = list(range(30700, 30724))
ARMS = (
    "trained",
    "frozen",
    "SSS",
    "SSS-only-prediction",
    "SSS-only-gate",
    "SSS-only-motor",
    "SSS-late",
    "SSSS",
    "SSSS-late",
    "SSSS-each",
    "SSSSSS",
    "SSSSSS-late",
    "SSSSSS-each",
    "SSM-each",
    "SSN-each",
)
CONTRASTS = {
    "recovery": ("SSS-only-prediction", "SSS"),
    "location": ("SSS-only-prediction", "SSS-only-gate"),
    "preservation": ("SSSSSS-each", "SSSSSS-late"),
}
MARGIN = 0.10
ALPHA = 0.05 / len(CONTRASTS)


def designs():
    initial = search()
    return {k: initial[k] for k in ARMS} | {"SS-each": condition("SS", every=1)}


def paired(starts):
    comparisons = {}
    for name, (left, right) in CONTRASTS.items():
        gains = [s[left]["joint"] - s[right]["joint"] for s in starts.values()]
        n = len(gains)
        wins = sum(g > MARGIN for g in gains)
        comparisons[name] = estimate(gains, 1 - ALPHA) | {
            "above_margin": wins,
            "tail": sum(comb(n, k) for k in range(wins, n + 1)) / 2**n,
        }
    return comparisons


def bits(values):
    if len(values) != 18:
        raise ValueError("the panel must cover all 18 cases")
    return sum(int(passed) << i for i, passed in enumerate(values))


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected network sample")
    masks = {}
    for row in rows:
        meta = row["description"]
        n = meta["seed"]
        measured = outcomes(n, *check(n, meta["spec"], row["records"]))
        masks.setdefault(str(n), {})[meta["name"]] = {
            k: bits(measured[k]) for k in ("full", "exact")
        }
    x["masks"] = masks
    x["comparisons"] = paired(x["starts"])
    return x


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
