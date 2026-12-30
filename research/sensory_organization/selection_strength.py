"""Calibrate acquisition and inhibition under equal-dose contradictory questions."""

from .selection_search import study, variant

SEEDS = list(range(29730, 29736))


def designs():
    result = {}
    for rate in (35, 60, 90):
        for ratio in (10, 13, 16, 19):
            result[f"ss-{rate}-{ratio}"] = variant("SS", rate=rate / 1000, ratio=ratio / 100)
            result[f"via-{rate}-{ratio}"] = variant(
                "SS", rate=rate / 1000, ratio=ratio / 100, route="separate"
            )
    for mode in ("SS", "SN", "NS", "FF", "SF", "FS"):
        for name, options in {
            "base": {},
            "lower": {"ratio": 0.12},
            "direct": {"relay": False, "eye": 0.51},
            "longer": {"prefix": 3000},
            "larger": {"eye": 0.44},
        }.items():
            result[f"{mode}-{name}"] = variant(mode, **({"rate": 0.06, "ratio": 0.16} | options))
    return result


if __name__ == "__main__":
    study(SEEDS, designs())
