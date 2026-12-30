"""Follow the original and changed choices through reversal and relearning under local limits."""

from sensory_organization.forecast_search import run

from .retention import REVISION, capture, check, condition, describe

SEEDS = list(range(30680, 30684))


def designs():
    programs = ["S" * j for j in (1, 2, 4, 6, 8, 10)]
    for lesson in ("M", "N"):
        programs.extend([lesson, lesson * 2])
        programs.extend("SS" + lesson * j for j in (1, 2, 3, 4, 6))
        programs.extend("SS" + lesson * 4 + "S" * j for j in (1, 2, 3, 4))
    return {program: condition(program, every=1) for program in programs}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
