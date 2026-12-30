"""Independently count matched trigger differences and early releases after replay."""

from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.trials import read

from .audit_timing_pairs import audit as replay
from .cohort import records

SEEDS = range(31500, 31520)
NAMES = {"h1", "h4", "h16", "both12", "fixed13", "both13", "silent", "fixed", "together", "input"}
MODES = ["nominal", "lead22", "split22", "abort2"]


def thresholds(x):
    def compare(first, second, *, alarms=False):
        data = []
        for n in SEEDS:
            s = x["starts"][str(n)]
            a, b = s[first], s[second]
            if alarms:
                value = b["abort2"]["triggered"] - a["abort2"]["triggered"]
            else:
                value = a["lead22"]["timely"] - b["lead22"]["timely"]
            if abs(156 * value - round(156 * value)) > 1e-8:
                raise ValueError("the two meanings gave different timing outcomes")
            data.append(round(156 * value))
        return {"gain": sum(data), "wins": len([v for v in data if v >= 1])}

    cases = {
        "plasticity": {
            "input": compare("h4", "input"),
            "input_abort": compare("h4", "input", alarms=True),
            "silent": compare("h4", "silent"),
            "silent_abort": compare("h4", "silent", alarms=True),
        },
        "spacing": {"together": compare("h4", "together")},
        "partition": {"h16": compare("h1", "h16")},
        "inhibition": {"gain10": compare("h4", "fixed"), "gain13": compare("fixed13", "both13")},
    }
    expected = {}
    for key, contrasts in cases.items():
        minimum, required = (94, 15) if key in ("partition", "spacing") else (312, 16)
        passed = (
            min(v["gain"] for v in contrasts.values()) >= minimum
            and min(v["wins"] for v in contrasts.values()) >= required
        )
        expected[key] = {"comparisons": contrasts, "passed": passed}
    if expected != x["decisions"]:
        raise ValueError("different result for a registered timing test")


def audit(rows, x):
    counts = replay(rows, x, seeds=SEEDS, names=NAMES, modes=MODES)
    thresholds(x)
    return counts


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
