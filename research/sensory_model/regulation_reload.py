"""Cross-process test on raw pixel changes with both architectures on matched seeds."""

from sensory_organization.forecast_search import run
from sensory_organization.trials import NOVEL

from .regulation import REVISION
from .validation import capture, check, describe

SEEDS = list(range(30640, 30664))


def designs():
    return {
        f"{name}-{v}": {"view": v, "regulator": active}
        for name, active in (("original", False), ("predict", True))
        for v in NOVEL
    }


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
