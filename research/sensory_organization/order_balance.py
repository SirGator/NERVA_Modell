"""Separate order sensitivity from motor saturation and initial signal strength."""

from .full_frames import REVISION, complete, regional
from .order_calibration import series

SEEDS = list(range(29074, 29082))
SETTINGS = {
    # Low, mid and high recruitment of sensory and motor cells.
    "quiet": (0.34, 500.0, 0.065, 0.034),
    "medium": (0.38, 800.0, 0.085, 0.032),
    "original": (0.40, 500.0, 0.11, 0.030),
    "light": (0.40, 500.0, 0.065, 0.034),
    "lower": (0.40, 500.0, 0.065, 0.038),
    "low": (0.40, 500.0, 0.065, 0.042),
    "long": (0.34, 1300.0, 0.085, 0.032),
}


def arms():
    for k, (eye, tau, motor, depression) in SETTINGS.items():
        for mode in ("per_cell", "per_contact"):
            yield (
                f"{k}-{mode}",
                complete(
                    {"eye": eye, "tau": tau, "motor": motor, "depression": depression}, mode=mode
                ),
            )
    for e in (30, 34):
        for t in ("uniform", "split", "interleaved"):
            for mode in ("per_cell", "per_contact"):
                for learn in (False, True):
                    label = f"relay{e}-{t}-{mode}-{int(learn)}"
                    yield label, regional(e / 100, timing=t, learning=learn, mode=mode)
    for rate in (20, 40, 60):
        for ratio in (520, 580, 640):
            for mode in ("per_cell", "per_contact"):
                yield (
                    f"strength{rate}-{ratio}-{mode}",
                    complete(
                        {
                            "rate": rate / 1000,
                            "depression": (rate * ratio) / 1_000_000,
                            "eye": 0.38,
                            "motor": 0.075,
                            "tau": 800.0,
                        },
                        mode=mode,
                    ),
                )
    for t in (15000, 60000):
        for mode in ("per_cell", "per_contact"):
            yield (
                f"tau{t}-{mode}",
                complete(
                    {
                        "pair_tau": float(t),
                        "eye": 0.38,
                        "motor": 0.085,
                        "depression": 0.032,
                        "tau": 800.0,
                    },
                    mode=mode,
                    matched=False,
                ),
            )


def cases():
    return dict(arms())


if __name__ == "__main__":
    series(__doc__, SEEDS, cases(), REVISION)
