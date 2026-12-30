"""Cross the five existing retinal measurements with both orders of the new questions."""

from .cohort import run
from .question_memory import REVISION, SEEDS, capture, check, report
from .question_scale import setting
from .spatial import LAYOUTS


def designs():
    return {
        label + ("-flip" if flip else "-original"): setting("physical", "large", 1.025, 0.21, 0.45)
        | {"layout": label, "flip": flip}
        for label in LAYOUTS
        for flip in (False, True)
    }


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
