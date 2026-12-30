"""Identify the projections that make new motor bindings displace earlier ones."""

from .calibrate import series
from .recruitment import ordered
from .relay import layout, variant

REVISION = "49ba176fe0db4cd6892dc0aa0127ee93121be1b5"
SEEDS = list(range(29040, 29048))


def path(s, t):
    if s == t:
        return "core" if s < 2 else "side"
    if (s < 2) == (t < 2):
        return "peer"
    return "inward" if s >= 2 else "outward"


def allow(*families):
    return [[path(s, t) in families for t in range(4)] for s in range(4)]


def circuit(*families, **kwargs):
    return layout(learning=allow(*families), **kwargs)


def cases():
    designs = {}
    arms = {
        "all": ("core", "side", "inward", "outward"),
        "readout": (),
        "within": ("core", "side"),
        "bridges": ("inward", "outward"),
        "forward": ("outward",),
        "return": ("inward",),
        "no-forward": ("core", "side", "inward"),
        "no-return": ("core", "side", "outward"),
        "aux": ("side",),
        "central": ("core",),
    }
    for k, params in {
        "original": (0.39, 0.03, 0.016, 0.002),
        "sensitive": (0.51, 0.08, 0.028, 0.004),
    }.items():
        for label, groups in arms.items():
            designs[f"{k}-{label}"] = variant(*params, circuit=circuit(*groups))
    for k, motor, rate, ltd in [
        ("modest", 0.07, 0.024, 0.002),
        ("firm", 0.09, 0.035, 0.005),
        ("no-ltd", 0.08, 0.03, 0),
        ("bright", 0.10, 0.032, 0.006),
    ]:
        for option, groups in [("local", ("core", "side", "inward")), ("readout", ())]:
            designs[f"{k}-{option}"] = variant(0.51, motor, rate, ltd, circuit=circuit(*groups))
    return ordered(designs)


if __name__ == "__main__":
    series(__doc__, SEEDS, cases(), REVISION)
