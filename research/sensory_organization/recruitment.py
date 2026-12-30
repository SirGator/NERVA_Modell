"""Check whether an accurate learned action uses the recurrent circuit."""

from .calibrate import series
from .priming import BASE

REVISION = "fd937458df55cf91198e53bcee73e04622809cbb"
SEEDS = list(range(29018, 29026))
PULSE = BASE | {"depression": 0.0}


def ordered(designs):
    return {
        f"{name}-{tag}": spec | {"first": index}
        for name, spec in designs.items()
        for index, tag in enumerate(("ab", "ba"))
    }


def cases():
    designs = {
        "nominal": {"settings": PULSE},
        "no_pulse": {"settings": PULSE | {"prime": 0}},
        "no_inner": {"settings": PULSE | {"horizontal": 0.0, "inner_plastic": False}},
        "no_updates": {"settings": PULSE, "frozen": [0, 1]},
        "no_motor": {"settings": PULSE | {"motor_plastic": False}},
        "restricted": {"settings": PULSE | {"inner_plastic": False}},
    }
    for value in (140, 160, 180, 200):
        for tag, overrides in [
            ("same", {}),
            ("modest", {"motor": 0.035}),
            ("decay", {"motor": 0.05, "depression": 0.003}),
            ("strong", {"motor": 0.04, "rate": 0.032, "depression": 0.007}),
            ("quiet", {"motor": 0.04, "eye": 0.40}),
        ]:
            designs[f"{tag}{value}"] = {
                "settings": PULSE | overrides | {"horizontal": value / 1000}
            }
    return ordered(designs)


if __name__ == "__main__":
    series(__doc__, SEEDS, cases(), REVISION)
