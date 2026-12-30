"""Distinguish local lamp prediction from motor feedback around the latency boundary."""

from .inhibition import REVISION, capture, check_family, describe, design, run

# Pilot: inhibition fires at 3441 us with the local lamp input and at 3641
# with the motor collateral. Inputs from the real lamp arrive 1300 us later.
# With an output latency of 8500 the expected boundaries are 10641 and 10841.
SEEDS = list(range(30420, 30432))
TIMES = (10640, 10641, 10840, 10841, 12000)


def designs():
    def control(delay):
        return design(times=TIMES, delay=delay, frozen=True, keep_collateral=True)

    return {
        "local": design(times=TIMES),
        "feedback": control(8500),
        "local_late": design(times=TIMES, delay=8700),
        "feedback_early": control(8300),
        "cut": design(times=TIMES, weight=0.0),
    }


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
