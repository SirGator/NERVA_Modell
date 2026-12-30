"""Search for a smaller set of weakened contacts on the original exploratory starts."""

from itertools import product

from .forecast_search import run
from .guard_confirmation import BRANCHES, capture, check_family, summarize
from .guards import REVISION, SEEDS

LEVELS = (0, 2, 3, 4, 5, 6, 8)


def designs():
    plans = {}
    for swap, branch in product((0, 1), BRANCHES):
        base = {"swap": swap, "branch": branch, "learning": "motor"}
        plans[f"{swap}-free-{branch}"] = base
        for threshold, control in product(LEVELS, (False, True)):
            tag = "random" if control else "guard"
            plans[f"{swap}-{tag}{threshold}-{branch}"] = base | {
                "guard": {
                    "kind": "decreased",
                    "since": 36,
                    "randomize": control,
                    "minimum": threshold / 256,
                }
            }
    return plans


def describe(rows):
    starts, means = summarize(rows, SEEDS)
    for s in starts.values():
        for branch in BRANCHES:
            previous = 1920
            for t in LEVELS:
                local = s[f"guard{t}-{branch}"]["fixed"]
                if local != s[f"random{t}-{branch}"]["fixed"] or local > previous:
                    raise ValueError("unmatched or increasing contact selection")
                previous = local
    return {"starts": starts, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
