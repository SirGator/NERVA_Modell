"""Shift the four boundary probes by 600 us for the slower prediction group."""

from .inhibitory_delay import (
    REVISION,
    SEEDS,
    capture,
    check_family,
    describe,
    designs,
    run,
)

TIMES = [11240, 11241, 11440, 11441, 12000]


def shifted():
    return {k: x | {"test_times": TIMES} for k, x in designs().items()}


if __name__ == "__main__":
    run(SEEDS, shifted(), describe, REVISION, capture, check_family)
