"""Recount the timing criteria from the independently replayed comparison."""

from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.trials import read

from .audit_time_gate import audit as replay
from .cohort import records

SEEDS = range(31450, 31474)
MODES = ["nominal", "lead22", "split22", "sweep22", "lead23", "abort1", "abort2"]


def thresholds(x):
    normal = 0
    wins = {"fast": 0, "idle": 0}
    triggered = {"abort1": 0, "abort2": 0}
    kept = dict(triggered)
    for n in SEEDS:
        s = x["starts"][str(n)]
        cases = round(312 * s["copy"]["lead22"]["identical"])
        normal += cases
        for arm in wins:
            wins[arm] += cases - round(s[arm]["lead22"]["identical"] * 312) >= 32
        for k in triggered:
            alarms = round(312 * s["copy"][k]["triggered"])
            triggered[k] += alarms
            kept[k] += round(312 * s["idle"][k]["triggered"]) - alarms >= 32
    expected = {
        "complete": {
            "identical": normal,
            "wins": wins,
            "passed": normal >= 7414 and wins["fast"] >= 20 and wins["idle"] >= 20,
        },
        "interrupted": {
            "triggered": triggered,
            "wins": kept,
            "passed": all(triggered[k] <= 74 and kept[k] >= 20 for k in kept),
        },
    }
    if expected != x["decisions"]:
        raise ValueError("the recorded decisions differ from the preregistered rules")


def audit(rows, x):
    counts = replay(rows, x, seeds=SEEDS, names={"copy", "fast", "idle"}, modes=MODES)
    thresholds(x)
    return counts


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
