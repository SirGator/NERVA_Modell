"""Separate query-letter coincidences from direct letter-letter coincidences."""

from .position import PREFIX
from .position_search import routed, series, variant

SEEDS = list(range(29710, 29716))


def lead(
    prefix=2400,
    gap=1200,
    eye=0.34,
    rate=0.04,
    ratio=0.26,
    relay=True,
    delays=None,
    conditions=("first_cue",),
    **kwargs,
):
    fn = routed if relay else variant
    spec = fn(
        eye=eye,
        rate=rate,
        ratio=ratio,
        lag=gap,
        prefix=prefix,
        training="first_cue",
        conditions=list(conditions),
        **kwargs,
    )
    short, long = delays if delays is not None else (prefix, prefix + gap)
    spec["layout"].update(spread_us=short, second_spread_us=long)
    return spec


def designs():
    arms = {}
    for prefix, gap in ((1200, 1200), (2400, 1200), (1200, 2400), (3000, 1200), (1800, 1200)):
        for eye in (0.28, 0.31, 0.34, 0.38, 0.42):
            arms[f"relay-{prefix}-{gap}-{round(eye * 100)}"] = lead(prefix, gap, eye)
        for eye in (0.36, 0.51):
            arms[f"plain-{prefix}-{gap}-{round(eye * 100)}"] = lead(prefix, gap, eye, relay=False)
    for name, args in {
        "one_delay": {"delays": (2400, 2400)},
        "two_delayed": {"delays": (3600, 2400)},
        "synchronous": {"delays": (1200, 2400)},
        "cell": {"mode": "per_cell"},
        "both": {"turns": 4},
        "separate": {"route": "separate"},
        "cut": {"route": "pairs"},
        "fixed": {"freeze": True},
        "variable": {"vary_question": True},
        "mixed": {"timing": "interleaved"},
        "uniform": {"timing": "uniform"},
        "reverse": {"timing": "reverse"},
    }.items():
        arms["control-" + name] = lead(**args)
    for p in (1200, 2400):
        arms[f"test-{p}"] = lead(prefix=p, conditions=PREFIX)
    return arms


if __name__ == "__main__":
    series(SEEDS, designs())
