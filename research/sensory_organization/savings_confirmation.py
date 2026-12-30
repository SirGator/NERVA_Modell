"""Prespecified visual recovery on new graphs, keeping losses separate from new acquisitions."""

from .relearning import specifications
from .relearning_pilot import series
from .savings import cases

SEEDS = list(range(29820, 29868))


def designs():
    return {k: v | {"persistence": True} for k, v in specifications().items()}


if __name__ == "__main__":
    series(SEEDS, designs(), cases)
