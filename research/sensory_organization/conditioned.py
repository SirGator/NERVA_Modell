"""Confirm question-dependent action or complete silence on held-out visual patterns."""

from itertools import product
from statistics import mean

from .selection_search import study, variant

SEEDS = list(range(29760, 29796))
HISTORIES = ("SS", "SN", "NS")
CIRCUITS = ("relay38", "plain51", "relay51", "plain38")


def designs():
    return {
        f"{c}-{h}": variant(
            h, rate=0.06, ratio=0.16, relay=c.startswith("relay"), eye=int(c[-2:]) / 100
        )
        for c, h in product(CIRCUITS, HISTORIES)
    }


def differential(starts, circuit, key):
    """Use the exact same two blocks of visual examples for both null histories."""
    return [
        starts[str(s)][f"{circuit}-SS"][key]
        - mean(starts[str(s)][f"{circuit}-{p}"][key] for p in ("SN", "NS"))
        for s in SEEDS
    ]


if __name__ == "__main__":
    study(SEEDS, designs())
