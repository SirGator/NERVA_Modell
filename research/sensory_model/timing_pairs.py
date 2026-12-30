"""Study local learning in a timing region with paired inhibitory output."""

from .cohort import run
from .orienting import capture, check, describe
from .pacing import variant
from .time_gate import LATE
from .time_suppression import SEEDS, suppress

REVISION = "3d6e1b7076136b86690e6a1e6f35e6ddc49cab47"
MODES = ("nominal", "lead22", "split22", "sweep22", "abort2")


def relay(parts=4, bridges=None, *, strength=0.1, exposure="split", modes=MODES, **options):
    clock = suppress(parts, bridges, strength=strength, drive=0.82, paired_relay=True, **options)
    return variant(LATE | {"onset": clock["onset"]}, modes) | {
        "fragment": 3,
        "timing_exposure": exposure,
    }


def designs():
    return {
        "h4": relay(),
        "fixed": relay(learn_inner=False, learn_input=False),
        "input": relay(learn_inner=False),
        "inner": relay(learn_input=False),
        "silent": relay(exposure="silent"),
        "together": relay(exposure="together"),
        **{f"h{n}": relay(n) for n in (1, 2, 3, 6, 8, 16)},
        "cut": relay(4, 0),
        "wide": relay(4, 4),
        "clusters": relay(shape="clusters"),
        "layers": relay(shape="layers"),
        **{
            f"{k}{p}": relay(strength=p / 100, learn_input=k != "fixed", learn_inner=k == "both")
            for p in (12, 13)
            for k in ("both", "input", "fixed")
        },
    }


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
