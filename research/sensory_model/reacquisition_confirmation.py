"""Prespecified comparisons of reacquisition on the same initially acquired and lost cases."""

from math import comb
from statistics import mean

from sensory_organization.estimates import estimate
from sensory_organization.forecast_search import run

from .reacquisition import HISTORY, REVISION, STEPS, capture, check, describe
from .reacquisition import designs as plans

SEEDS = list(range(30780, 30804))
PAIRS = (("rule", "opposite"), ("motor", "alternate"))
MARGIN = 0.02
ALPHA = 0.05 / 6


def designs():
    return plans(HISTORY | {"rule_only": "NNNN", "motor_only": "MMMM"})


def area(masks, eligible):
    if not eligible:
        return None
    numerator = sum(
        (masks[str(t)]["correct"] & eligible).bit_count() * (1 if t in (0, 192) else 2)
        for t in STEPS
    )
    return numerator / (16 * eligible.bit_count())


def selection(record, trained, other):
    # All trained arms solved the opposing assignment immediately
    # before the return. Fresh training uses the identical 192 episodes.
    a, b, c, d = (record[k]["masks"] for k in (trained, other, "fresh", trained + "_only"))
    eligible = a["-192"]["correct"] & a["0"][other] & b["0"][other] & d["0"][other]
    eligible &= ~(a["0"]["correct"] | b["0"]["correct"] | c["0"]["correct"] | d["0"]["correct"])
    return {
        "eligible": eligible,
        "experienced": area(a, eligible),
        "opposing": area(b, eligible),
        "fresh": area(c, eligible),
        "same_dose": area(d, eligible),
    }


def differences(starts):
    out = {}
    for new, alt in PAIRS:
        retained = [s[new] for s in starts.values()]
        observed = [s for s in retained if s["eligible"]]
        for key in ("opposing", "fresh", "same_dose"):
            # An empty start cannot demonstrate a benefit. It contributes
            # zero to the contrast, but no invented learning curve.
            gain = [s["experienced"] - s[key] if s["eligible"] else 0 for s in retained]
            n = len(gain)
            wins = sum(y > MARGIN + 1e-12 for y in gain)
            out[f"{new}-{key}"] = estimate(gain, 1 - ALPHA) | {
                "eligible": sum(s["eligible"].bit_count() for s in retained),
                "observed": len(observed),
                "experienced": mean(s["experienced"] for s in observed) if observed else None,
                "control": mean(s[key] for s in observed) if observed else None,
                "above_margin": wins,
                "tail": sum(comb(n, j) for j in range(wins, n + 1)) / 2**n,
            }
    return out


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected cohort")
    matched = {n: {k: selection(s, k, alt) for k, alt in PAIRS} for n, s in x["starts"].items()}
    return x | {"matched": matched, "comparisons": differences(matched)}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
