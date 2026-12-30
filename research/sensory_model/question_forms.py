"""Cross the seven new visual question pairs with the very same starts and practice histories."""

from collections import Counter
from itertools import product

from .cohort import run
from .question_memory import capture, check
from .question_memory import report as observations
from .question_practice import PAIRS, joint
from .question_spacing import ORDERS
from .question_spacing import designs as search

REVISION = "2629456248beb194ab2adbba93fe0c2c07c0a214"
SEEDS = list(range(31480, 31492))
ARMS = ("old1", "old96")


def designs():
    base = search()
    return {
        f"{pair}-{order}-{k}": base["source-" + order + "-" + k]
        | {"question_pairs": {"start": SEEDS[0], "pairs": [pair]}}
        for pair, order, k in product(PAIRS, ORDERS, ARMS)
    }


def decisions(differences):
    def measure(d, denominator, factor):
        wins = sum(gain > 0 for gain in d)
        cases = sum(d)
        return {
            "gain": cases,
            "cases": denominator,
            "wins": wins,
            "passed": wins >= 9 and cases * factor >= denominator,
        }

    count = 36 * len(differences)
    return {
        "kn_vs_oq": measure([p["kn"] - p["oq"] for p in differences.values()], count, 10),
        "pooled": measure([sum(p.values()) for p in differences.values()], 7 * count, 20),
    }


def summarize(starts):
    totals = {p: {k: Counter() for k in ARMS} for p in [*PAIRS, "all"]}
    differences = {}
    for seed, rows in starts.items():
        first = None
        differences[seed] = Counter()
        for pair, order in product(PAIRS, ORDERS):
            arms = {k: rows[f"{pair}-{order}-{k}"] for k in ARMS}
            ref = arms["old1"]["masks"]
            if first is None:
                first = ref["96"]["first"]
            for k, entry in arms.items():
                states = entry["masks"]
                if (
                    states["96"]["first"] != first
                    or states["96"] != ref["96"]
                    or states["192"] != ref["192"]
                ):
                    raise ValueError("unmatched prior knowledge or second lessons")
                final = states["384"]
                both = joint(entry)
                alternative = joint(arms["old96" if k == "old1" else "old1"])
                values = {
                    "initial": first["correct"].bit_count(),
                    "old": final["first"]["correct"].bit_count(),
                    "new": final["second"]["correct"].bit_count(),
                    "joint": both.bit_count(),
                    "internal": joint(entry, "internal").bit_count(),
                    "transfer": joint(entry, "transfer").bit_count(),
                    "unique": (both & ~alternative).bit_count(),
                }
                for name in (pair, "all"):
                    totals[name][k].update(values)
                differences[seed][pair] += both.bit_count() * (1 if k == "old1" else -1)
    return {"totals": totals, "difference": differences, "decisions": decisions(differences)}


def report(rows):
    x = observations(rows)
    return x | summarize(x["starts"])


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
