"""Confirm blind local contact selection against randomized recipients and a fixed circuit."""

from statistics import mean

from .calibration_search import run
from .estimates import estimate

REVISION = "7a63c7cc30e6fb4a4d87dcc5f814ae4d33114b27"
SEEDS = list(range(29920, 29960))
MODES = ("free", "onset", "onsetcontrol", "pair", "paircontrol", "oracle", "all")
FIELDS = ("both", "acquire", "kept", "old", "new", "tie", "silent", "known", "accuracy")


def report(starts):
    if set(starts) != set(map(str, SEEDS)) or any(set(x) != set(MODES) for x in starts.values()):
        raise ValueError("incomplete confirmation")

    def contrast(a, b, main):
        return {
            k: estimate(
                [starts[str(s)][a][k] - starts[str(s)][b][k] for s in SEEDS],
                0.975 if main and k == "both" else 0.95,
            )
            for k in FIELDS
        }

    comparisons = {
        "random": contrast("onset", "onsetcontrol", True),
        "all": contrast("onset", "all", True),
        "free": contrast("onset", "free", False),
        "reference": contrast("onset", "oracle", False),
        "pair": contrast("pair", "paircontrol", False),
        "time": contrast("onset", "pair", False),
    }
    return {
        "primary": {k: comparisons[k]["both"] for k in ("random", "all")},
        "contrasts": comparisons,
        "means": {
            m: {k: mean(x[m][k] for x in starts.values()) for k in starts[str(SEEDS[0])][m]}
            for m in MODES
        },
        "starts": starts,
    }


if __name__ == "__main__":
    run(SEEDS, MODES, report, revision=REVISION, native=True)
