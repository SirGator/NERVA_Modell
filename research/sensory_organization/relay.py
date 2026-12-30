"""Calibrate neural transmission through two additional compartments, with no bypass."""

from .calibrate import series
from .recruitment import ordered
from .survey import BASE, ring

REVISION = "5484201867b6f17fa09afe395aa12edc871d166b"
SEEDS = list(range(29034, 29040))


def layout(route="via", ports="relay", timing="uniform", **options):
    return ring(4, 6, route=route, ports=ports, timing=timing, **options)


def variant(
    outward,
    motor,
    rate,
    depression,
    *,
    eye=0.30,
    horizontal=0.10,
    inward=0.10,
    circuit=None,
    frozen=False,
    **options,
):
    return {
        "settings": BASE
        | {
            "eye": eye,
            "horizontal": horizontal,
            "inward": inward,
            "motor": motor,
            "outward": outward,
            "rate": rate,
            "depression": depression,
        }
        | options,
        "layout": layout() if circuit is None else circuit,
        "frozen": [0, 1] if frozen else [],
    }


def cases():
    designs = {}
    for o in (350, 390, 450, 510):
        for tag, args in {
            "initial": (0.060, 0.024, 0.003),
            "low": (0.030, 0.016, 0.002),
            "quick": (0.045, 0.018, 0.006),
            "slow": (0.048, 0.011, 0.002),
            "balanced": (0.030, 0.024, 0.008),
        }.items():
            designs[f"{tag}{o}"] = variant(o / 1000, *args)
    designs.update(
        {
            "core": variant(0.390, 0.030, 0.016, 0.002, circuit=layout(ports="core")),
            "cut": variant(0.390, 0.030, 0.016, 0.002, circuit=layout("pairs")),
            "stable": variant(0.510, 0.045, 0.018, 0.006, inner_plastic=False),
            "frozen": variant(0.390, 0.030, 0.016, 0.002, frozen=True),
        }
    )
    return ordered(designs)


if __name__ == "__main__":
    series(__doc__, SEEDS, cases(), REVISION)
