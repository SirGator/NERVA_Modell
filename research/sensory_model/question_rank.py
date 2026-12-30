"""Confirm simultaneous retrieval at two practice lengths with one fixed rate per threshold rank."""

from collections import Counter

from .cohort import run
from .question_memory import capture, check
from .question_memory import report as observations
from .question_rates import REVISION, variant

SEEDS = list(range(31340, 31364))
ARMS = ("unchanged", "uniform", "low", "high", "reverse")
ORDERS = ("original", "flip")


def designs():
    return {name + "-" + order: variant(name, order == "flip") for name in ARMS for order in ORDERS}


def counts(row):
    x = row["masks"]
    old = x["96"]["first"]
    score = {"initial": old["correct"].bit_count()}
    joint = []
    for key, step in (("early", "192"), ("late", "288")):
        a, b = x[step]["first"], x[step]["second"]
        for field in ("correct", "transfer", "internal"):
            both = old[field] & a[field] & b[field]
            score[key + "_" + field] = both.bit_count()
            if field == "correct":
                joint.append(both)
        score[key + "_a"] = a["correct"].bit_count()
        score[key + "_b"] = b["correct"].bit_count()
    score["gained"] = (joint[1] & ~joint[0]).bit_count()
    score["lost"] = (joint[0] & ~joint[1]).bit_count()
    return score


def summarize(starts):
    totals = {}
    differences = {}
    for n, group in starts.items():
        by_start = {}
        for label, obs in group.items():
            name, _ = label.split("-")
            row = counts(obs)
            for k in (label, name):
                totals.setdefault(k, Counter()).update(row)
            by_start[name] = by_start.get(name, 0) + row["early_correct"]
        differences[n] = by_start["low"] - by_start["uniform"]
    return {"totals": totals, "difference": differences}


def report(rows):
    results = observations(rows)
    return results | summarize(results["starts"])


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
