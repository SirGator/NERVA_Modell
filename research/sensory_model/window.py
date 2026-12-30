"""Separate evidence accumulation, retinal storage and recovery on the open onset panel."""

from sensory_organization.forecast_search import run

from .orienting import MODES, SEEDS, TISSUE, capture, check, describe
from .pacing import CLOCK, variant

REVISION = "6584ea7c9329e6869659cc381b6346abd6d570a6"
WINDOW = CLOCK | {
    "threshold": 13.0,
    "trigger_tau": 400.0,
    "integration": 1000.0,
    "hold_refractory": 100,
}


def designs():
    four = TISSUE | {"parts": 4, "bridges": 2}
    return {
        "joint": variant(WINDOW, MODES),
        "early": variant(WINDOW | {"threshold": 12.0}, MODES),
        "trigger": variant(WINDOW | {"trigger_tau": 200.0}, MODES),
        "memory": variant(WINDOW | {"integration": 800.0}, MODES),
        "recovery": variant(WINDOW | {"hold_refractory": 300}, MODES),
        "old": variant(CLOCK | {"threshold": 13.0}, MODES),
        "tissue": variant(WINDOW | {"threshold": 160.0, "onset": four}, MODES),
        "fixed": variant(
            WINDOW
            | {"threshold": 160.0, "onset": four | {"learn_input": False, "learn_inner": False}},
            MODES,
        ),
    }


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
