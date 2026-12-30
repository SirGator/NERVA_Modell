"""Confirm equal-duration and equal-content practice contrasts on seven new question pairs."""

from collections import Counter
from itertools import product

from .cohort import run
from .glyph_inputs import ALPHABETS
from .question_memory import capture, check
from .question_memory import report as observations
from .question_rates import REVISION
from .question_spacing import ORDERS
from .question_spacing import designs as search

SEEDS = list(range(31400, 31428))
PAIRS = ["".join(p) for p in zip(*ALPHABETS, strict=True)]
ARMS = ("short", "long", "old96", "new96", "old1")
GROUPS = ("novel", "uf")


def designs():
    base = search()
    cycle = {"question_pairs": {"start": SEEDS[0], "pairs": PAIRS}}
    return {
        f"{group}-{order}-{label}": base[f"source-{order}-{label}"]
        | (cycle if group == "novel" else {})
        for group, order, label in product(GROUPS, ORDERS, ARMS)
    }


def joint(row, field="correct"):
    states = row["masks"]
    end = states[max(states, key=int)]
    return states["96"]["first"][field] & end["first"][field] & end["second"][field]


def summary(starts):
    totals = {}
    contrasts = {}
    for n, rows in starts.items():
        contrasts[n] = {}
        for group in GROUPS:
            pair = PAIRS[(int(n) - SEEDS[0]) % len(PAIRS)] if group == "novel" else "uf"
            diff = Counter()
            for order in ORDERS:
                block = {k: rows[f"{group}-{order}-{k}"] for k in ARMS}
                selected = joint(block["old96"])
                for k, row in block.items():
                    s = row["masks"]
                    if any(s[t] != block["short"]["masks"][t] for t in ("96", "192")):
                        raise ValueError("different results before the change of schedule")
                    end = s[max(s, key=int)]
                    both = joint(row)
                    a = (selected & ~both).bit_count()
                    b = (both & ~selected).bit_count()
                    values = {
                        "initial": s["96"]["first"]["correct"].bit_count(),
                        "early": (
                            s["96"]["first"]["correct"]
                            & s["192"]["first"]["correct"]
                            & s["192"]["second"]["correct"]
                        ).bit_count(),
                        "old": end["first"]["correct"].bit_count(),
                        "new": end["second"]["correct"].bit_count(),
                        "joint": both.bit_count(),
                        "internal": joint(row, "internal").bit_count(),
                        "transfer": joint(row, "transfer").bit_count(),
                        "gained": a,
                        "lost": b,
                    }
                    diff[k] += a - b
                    for label in {group, group + "-" + order, pair}:
                        totals.setdefault(label, {}).setdefault(k, Counter()).update(values)
            contrasts[n][group] = diff
    return {"totals": totals, "difference": contrasts}


def report(rows):
    results = observations(rows)
    return results | summary(results["starts"])


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
