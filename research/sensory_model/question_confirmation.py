"""Confirm simultaneous retention at matched total limits, thresholds and teaching order."""

from .cohort import run
from .question_memory import REVISION, TYPES, capture, check, report
from .question_scale import setting

SEEDS = list(range(31310, 31334))


def matched(kind, shift):
    gate, low, high = (1.025, 0.21, 0.45) if shift else (1.08, 0.26, 0.54)
    result = setting(kind, "incoming", gate, low, high)
    scale = 5.2 / (1.075 + 1.0)
    result["config"]["maintenance"]["caps"].update(gate=1.075 * scale, prediction=scale)
    return result


def designs():
    out = {
        "physical-initial": setting("physical", "incoming", 1.08, 0.26, 0.54),
        "physical-threshold": setting("physical", "incoming", 1.025, 0.21, 0.45),
        "physical-total": matched("physical", False),
        "physical-unshifted": setting("physical", "large", 1.08, 0.26, 0.54),
        "physical-small": setting("physical", "equal", 0.925, 0.10, 0.235),
    }
    for kind in TYPES:
        out[kind + "-target"] = matched(kind, True)
        out[kind + "-source"] = setting(kind, "large", 1.025, 0.21, 0.45)
    return out


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
