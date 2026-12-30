"""Open comparison of parallel inhibitory timing tissue and direct accumulation."""

from .cohort import run
from .orienting import TISSUE, capture, check, describe
from .pacing import variant
from .window import WINDOW

REVISION = "8d03b9f2f0676f56fdfda671d0c62591406a9a8d"
SEEDS = list(range(31440, 31443))
MODES = ("nominal", "overload", "lead14", "lead15", "lead16", "split16", "sweep", "lead17")
LONG = WINDOW | {"threshold": 16.25, "trigger_tau": 4000.0}


def suppress(parts=4, bridges=None, *, strength=0.095, delay=900, **options):
    formation = (
        TISSUE
        | {
            "parts": parts,
            "bridges": (2 if parts > 1 else 0) if bridges is None else bridges,
            "drive": 0.72,
            "recurrent": 0.04,
            "threshold": 1.08,
            "suppression": {"strength": strength, "delay": delay},
        }
        | options
    )
    return LONG | {"onset": formation}


def designs():
    configs = {
        "previous": WINDOW,
        "direct14": WINDOW | {"threshold": 14.5, "trigger_tau": 820.0},
        "direct15": WINDOW | {"threshold": 15.02, "trigger_tau": 940.0},
        "long": LONG,
        "zero": suppress(strength=0.0),
        "late": suppress(delay=2200),
        "fixed": suppress(learn_input=False, learn_inner=False),
        "weak": suppress(strength=0.05),
        "strong": suppress(strength=0.14),
        **{f"h{n}": suppress(n) for n in (1, 2, 3, 4, 6, 8, 16)},
        "cut": suppress(4, 0),
        "wide": suppress(4, 4),
        "layers": suppress(shape="layers"),
        "clusters": suppress(shape="clusters"),
    }
    return {k: variant(clock, MODES) for k, clock in configs.items()}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
