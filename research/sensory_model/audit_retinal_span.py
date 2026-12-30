"""Audit radius and threshold interventions including both alignment strengths."""

from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.trials import read

from .audit_retinal_support import audit as inspect
from .cohort import records

# One-based signed addresses in the deliberately added 3x3 patterns.
SQUARE = (20497, 20498, 21777, 21778, 20499, 21779, 23057, 23058, 23059)
TRIALS = {
    "still": (),
    "move": (),
    "pair": SQUARE[:2],
    "trio": SQUARE[:3],
    "four": SQUARE[:4],
    "seven": SQUARE[:7],
    "minus": tuple(-i for i in SQUARE[:7]),
    "eight": SQUARE[:8],
    "nine": SQUARE,
    "quiet7": SQUARE[:7],
    "quiet8": SQUARE[:8],
    "spread": tuple(range(20497, 20577, 10)),
}
LEVELS = {
    "near_strict": (1, 1, 0.985, 0.1),
    "near": (1, 1, 0.985, 0.03),
    "near8": (1, 1, 0.925, 0.03),
    "wide2": (1, 4, 0.985, 0.03),
    "wide": (1, 4, 0.925, 0.03),
    "wide_strict": (1, 4, 0.925, 0.1),
    "medium": (1, 3, 0.925, 0.03),
    "annulus": (2, 4, 0.925, 0.03),
}


def expected(k):
    first, last, center, veto = LEVELS[k]
    return veto, {
        "center": center,
        "lateral": 0.01,
        "restore": True,
        "learn": False,
        "span": {"inner": first, "outer": last, "radius": 4},
    }


def audit(rows, estimates):
    return inspect(rows, estimates, LEVELS, TRIALS, expected)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates)))
