"""Cross the two lesson orders with the shared practice pulse and learning controls."""

from .calibrate import series

REVISION = "4ca6153bb5567339c9febce9f8fcf4db8100f035"
SEEDS = list(range(29010, 29018))
BASE = {
    "eye": 0.42,
    "horizontal": 0.10,
    "motor": 0.06,
    "rate": 0.024,
    "depression": 0.008,
    "eye_plastic": False,
    "prime": 2400,
    "motor_refractory": 4900,
}


def cases():
    designs = {
        "old": {"prime": 0, "rate": 0.013, "depression": 0.007, "motor_refractory": 32000},
        "short_pause": {"prime": 0, "rate": 0.013, "depression": 0.007},
        "pulse_only": {"rate": 0.013, "depression": 0.007},
        "unprimed": {"prime": 0},
        "pulse": {},
        "no_depression": {"depression": 0.0},
        "motor_only": {"inner_plastic": False},
        "no_motor": {"motor_plastic": False},
        "frozen": {},
        "strong": {"rate": 0.032, "depression": 0.012},
        "mild": {"rate": 0.020, "depression": 0.005},
        "local": {"horizontal": 0.15},
        "deep": {"horizontal": 0.16, "eye": 0.45},
        "weak": {"eye": 0.395, "motor": 0.07},
        "narrow": {"rate": 0.032, "depression": 0.010, "motor": 0.04},
        "plastic": {"eye_plastic": True},
    }
    return {
        f"{key}-{order}": {
            "first": i,
            "settings": BASE | v,
            "frozen": [0, 1] if key == "frozen" else [],
        }
        for key, v in designs.items()
        for i, order in enumerate(("ab", "ba"))
    }


if __name__ == "__main__":
    series(__doc__, SEEDS, cases(), REVISION)
