"""Confirm the prospective effect of returning early-to-late contacts to baseline."""

from .estimates import estimate
from .pathways import METRICS, series

SEEDS = list(range(29400, 29440))
GROUPS = ("el", "le", "early", "late")


def report(starts):
    if set(starts) != set(map(str, SEEDS)):
        raise ValueError("unexpected starts")
    pairs = {"direction": ("el", "le"), "matched": ("early", "late"), "versus_free": ("el", "el")}
    contrast = {}
    for phase in ("acute", "held"):
        for name, (a, b) in pairs.items():
            comparator = "free" if name == "versus_free" else phase
            contrast[f"{phase}-{name}"] = {
                f: estimate(
                    [
                        starts[str(s)][f"{a}-{phase}"][f] - starts[str(s)][f"{b}-{comparator}"][f]
                        for s in SEEDS
                    ],
                    0.975 if name == "direction" and f == "both" else 0.95,
                )
                for f in METRICS
            }
    return {
        "primary": {k: contrast[k + "-direction"]["both"] for k in ("acute", "held")},
        "contrasts": contrast,
        "starts": starts,
    }


if __name__ == "__main__":
    series(SEEDS, GROUPS, report)
