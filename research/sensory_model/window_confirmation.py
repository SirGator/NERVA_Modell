"""Confirm recruitment of a shared timing pulse under unknown onsets and independent retinal jitter."""

from math import comb

from sensory_organization.estimates import estimate
from sensory_organization.forecast_search import run

from .fragments import MODES
from .orienting import capture, check, describe
from .pacing import variant
from .window import REVISION, WINDOW

SEEDS = list(range(30970, 30994))
CONTROLS = {
    "early": {"threshold": 12.0},
    "trigger": {"trigger_tau": 200.0},
    "memory": {"integration": 800.0},
    "recovery": {"hold_refractory": 300},
}
ALPHA = 0.05 / len(CONTROLS)


def designs():
    return {"joint": variant(WINDOW, MODES)} | {
        k: variant(WINDOW | override, MODES) for k, override in CONTROLS.items()
    }


def comparisons(starts):
    out = {}
    for ctrl in CONTROLS:
        gain = [
            s["joint"]["edge"]["identical"] - s[ctrl]["edge"]["identical"] for s in starts.values()
        ]
        n = len(gain)
        wins = sum(d > 0.25 + 1e-12 for d in gain)
        out[ctrl] = estimate(gain, 1 - ALPHA) | {
            "above_margin": wins,
            "tail": sum(comb(n, k) for k in range(wins, n + 1)) / 2**n,
        }
    return out


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected time-constant cohorts")
    return x | {"comparisons": comparisons(x["starts"])}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
