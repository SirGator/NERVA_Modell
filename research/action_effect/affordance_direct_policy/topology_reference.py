"""Finite-state reference calculations for the measured reader topology."""

import json
from collections import defaultdict
from functools import cache

from ..affordance_policy import study as room

POLICIES = ("uniform", "effective_oracle", "opponent_oracle")
HORIZONS = (1, 16, 32, 64, 80)


def reference(start, transitions, policy, horizon):
    states = sorted({before for before, _ in transitions})

    @cache
    def successors(previous, current):
        after = [transitions[current, key][0] for key in room.ACTIONS]
        if policy != "uniform":
            effective = [n for n in after if n != current]
            after = effective or [current]
        if policy == "opponent_oracle":
            without_return = [n for n in after if n != previous]
            after = without_return or after
        return tuple((previous if n == current else current, n) for n in after)

    def advance(masses, target=None):
        next_masses = defaultdict(float)
        for (previous, current), mass in masses.items():
            routes = successors(previous, current)
            for dest in routes:
                if dest[1] != target:
                    next_masses[dest] += mass / len(routes)
        return next_masses

    def hit_prob(target):
        if target == start:
            return 1.0
        unseen = {(None, start): 1.0}
        for _ in range(horizon):
            unseen = advance(unseen, target)
        return max(0.0, min(1.0, 1.0 - sum(unseen.values())))

    visible = returns = 0.0
    masses = {(None, start): 1.0}
    for _ in range(horizon):
        for (previous, current), mass in masses.items():
            destinations = successors(previous, current)
            visible += mass * sum(n != current for _, n in destinations) / len(destinations)
            returns += mass * sum(n != current and n == previous for _, n in destinations) / len(destinations)
        masses = advance(masses)

    assert abs(sum(masses.values()) - 1.0) < 1e-12
    return {"views": sum(hit_prob(s) for s in states), "effects": visible, "returns": returns}


def main():
    start, _, transitions = room.load_fixture()
    print(json.dumps({h: {p: reference(start, transitions, p, h) for p in POLICIES} for h in HORIZONS}, indent=2))


if __name__ == "__main__":
    main()
