"""What can be recovered after exposure to just one signed frame?"""

from functools import partial

from .spread import ARMS, REVISION, describe, designs
from .triples import INDICES, SIGNS, capture, check, run

# Vary one contact property at a time around the fast treatment.
SINGLE = ARMS | {
    "five": (0.038, 0.038, 30),
    "six": (0.032, 0.032, 30),
    "two": (0.049, 0.049, 45),
    "one": (0.049, 0.049, 80),
    "early": (0.049, 0.049, 15),
    "late": (0.049, 0.049, 120),
}

if __name__ == "__main__":
    run(
        INDICES,
        designs(SIGNS, SINGLE),
        partial(describe, groups=SIGNS, arms=SINGLE),
        REVISION,
        capture,
        check,
    )
