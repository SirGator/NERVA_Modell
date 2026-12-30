"""When should the visual clock release a question? Include physically interrupted inputs."""

from .cohort import run
from .orienting import capture, check, describe
from .pacing import variant
from .time_suppression import LONG, SEEDS, suppress
from .window import WINDOW

REVISION = "cefaa9e8a50e2e13fed4e509ab863ec704c5ed60"
MODES = ("nominal", "lead16", "lead22", "split22", "sweep22", "lead23", "abort1", "abort2")
LATE = WINDOW | {"threshold": 22.25, "trigger_tau": 5000.0, "hold_delay": 330}
RELAY = {"strength": 0.84, "delay": 900}
FULL = LATE | {"inhibitory_copy": RELAY}


def designs():
    configs = {
        "copy": FULL,
        "accumulate": LATE,
        "idle": LATE | {"inhibitory_copy": RELAY | {"strength": 0.0}},
        "fast": FULL | {"hold_delay": 100},
        "late": LATE | {"inhibitory_copy": RELAY | {"delay": 2200}},
        "second": LONG | {"inhibitory_copy": RELAY | {"strength": 0.805}},
        "parallel": suppress(),
        "tissue": LATE | {"onset": suppress()["onset"]},
        "strong": LATE | {"onset": suppress(strength=0.13)["onset"]},
    }
    return {k: variant(clock, MODES) | {"fragment": 3} for k, clock in configs.items()}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
