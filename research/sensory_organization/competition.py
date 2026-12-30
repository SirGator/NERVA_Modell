"""Explore matched excitatory and inhibitory gates on changing visual questions."""

from itertools import product

from .temporal import capture, check_family, describe, design, run

REVISION = "1a73a73b28c1c97263aa63e50527d4f8fd6b3515"
SEEDS = list(range(30450, 30456))


def gated(
    threshold=1.1,
    span=0.14,
    inhibition=1.05,
    opposite=True,
    image=0.925,
    drive=0.9,
    support=0.58,
    program="SS",
    **options,
):
    return design(
        program,
        vary=True,
        threshold=threshold,
        image=image,
        drive=drive,
        support=support,
        competition={"span": span, "inhibition": inhibition, "opposite": opposite},
        **options,
    )


def designs():
    grid = {
        f"lateral-{thr}-{width}-{weight}": gated(thr / 100, width / 100, weight / 100)
        for thr, width, weight in product((108, 110, 112), (8, 14, 20), (75, 90, 105))
    }
    return grid | {
        "baseline": design(vary=True),
        "lower": design(vary=True, threshold=1.09),
        "no_inhibition": gated(inhibition=0.0),
        "same": gated(opposite=False),
        "constant": gated(span=0.0),
        "weak": gated(image=0.85),
        "bright": gated(image=0.98),
        "slow": gated(integration=510.0),
        "fast": gated(integration=220.0),
        "demo": gated(support=0.89),
        "mixed": gated(timing="mixed"),
        "no_motor": gated(learn_response=False),
        "no_gate": gated(learn_gate=False),
    }


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
