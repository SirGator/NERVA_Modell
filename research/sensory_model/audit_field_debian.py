"""Rebuild moving and static RGB changes independently, including the second local projection."""

from argparse import ArgumentParser
from pathlib import Path

from sensory_organization.trials import read

from .audit_retinal_span import SQUARE
from .audit_retinal_support import audit as inspect
from .cohort import records

VETO = {"wide": 0.03, "off": 0.015, "focus": 0.015}
FIVE = tuple(20497 + i % 5 + 1280 * (i // 5) for i in range(17))


def near(origin):
    # The moved origin is (+1,-1) and the patch starts at (-3,+6)
    # relative to the cursor. Every signed address is one-based.
    return tuple(origin - 2 + i % 3 + (5 + i // 3) * 1280 for i in range(8))


TRIALS = {"still": ()}
for prefix in ("move", "rest"):
    TRIALS.update(
        {
            prefix + "clean": (),
            prefix + "near": near,
            prefix + "far": SQUARE[:8],
            prefix + "sixteen": FIVE[:16],
            prefix + "seventeen": FIVE,
        }
    )


def expected(k):
    return VETO[k], {
        "center": 0.925,
        "lateral": 0.01,
        "restore": True,
        "learn": False,
        "span": {"inner": 1, "outer": 4, "radius": 4},
        "focus": "opposite" if k == "focus" else "disconnected",
    }


def audit(rows, x):
    return inspect(rows, x, VETO, TRIALS, expected, dual=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
