"""Compare equal mean gains distributed across sensory threshold ranks, regions and polarities."""

from .cohort import run
from .question_memory import SEEDS, capture, check, report
from .question_scale import setting

REVISION = "ce608cac6120157747cea4ab3a385b2d31820495"
SLOW = {
    "unchanged": (255, 255, 1.0),
    "uniform": (255, 255, 0.75),
    "gate": (255, 0, 0.5),
    "prediction": (0, 255, 0.5),
    "low": (15, 15, 0.5),
    "high": (240, 240, 0.5),
    "opposite": (15, 240, 0.5),
    "reverse": (240, 15, 0.5),
    "even": (85, 85, 0.5),
    "odd": (170, 170, 0.5),
    "interleaved": (85, 170, 0.5),
    "swapped": (170, 85, 0.5),
}


def variant(name, flip):
    gate, prediction, scale = SLOW[name]
    spec = setting("physical", "large", 1.025, 0.21, 0.45)
    spec["config"]["slow"] = {"gate": gate, "prediction": prediction, "scale": scale}
    return spec | {"layout": "legacy", "flip": flip}


def designs():
    return {
        name + ("-flip" if flip else "-original"): variant(name, flip)
        for name in SLOW
        for flip in (False, True)
    }


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
