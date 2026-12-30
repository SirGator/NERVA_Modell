"""Confirm how much of a previous assignment can be moved by replacing one projection."""

from math import comb

from sensory_organization.estimates import estimate
from sensory_organization.forecast_search import run

from .exchange import PAIRS, REVISION, capture, check, describe, designs

SEEDS = list(range(31010, 31034))
TESTS = ("gate", "prediction", "both", "motor", "prediction-gate")
ALPHA = 0.05 / len(TESTS)
MARGIN = 0.05


def effects(row):
    # The denominator is fixed. A weak start, an unsuccessful exchange
    # or a failure to switch contributes its observed signed difference.
    def solved(k):
        return row[k]["96"]["correct"].bit_count()

    out = {}
    for bank in TESTS[:-1]:
        a, b = PAIRS[int(bank == "motor")]
        add = solved(f"{b}-{bank}") - solved(b)
        remove = solved(a) - solved(f"{a}-{bank}")
        out[bank] = (add + remove) / 36
    out["prediction-gate"] = out["prediction"] - out["gate"]
    return out


def comparisons(starts):
    rows = [effects(s) for s in starts.values()]
    diff = {}
    for k in TESTS:
        gains = [d[k] for d in rows]
        n = len(gains)
        wins = sum(d > MARGIN + 1e-12 for d in gains)
        diff[k] = estimate(gains, 1 - ALPHA) | {
            "above_margin": wins,
            "tail": sum(comb(n, j) for j in range(wins, n + 1)) / 2**n,
        }
    return diff


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)):
        raise ValueError("unexpected cohort")
    return x | {"comparisons": comparisons(x["starts"])}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
