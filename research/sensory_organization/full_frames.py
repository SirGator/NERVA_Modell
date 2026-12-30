"""An open search with complete, independently balanced visual presentations."""

from .convergence import MODES, variant
from .order_calibration import series
from .regional_learning import circuit
from .survey import ring

REVISION = "d7fb4666ff769900344d741f158f70d14408933c"
SEEDS = list(range(29068, 29074))
CONTROL = ("ordered", "sorted", "first", "last", "flat", "faster", "slower")


def complete(params=None, **options):
    return variant(full_frames=True, params=params, **options)


def regional(eye, outward=0.51, timing="uniform", learning=False, **options):
    params = {
        "eye": eye,
        "outward": outward,
        "inward": 0.1,
        "horizontal": 0.10,
        "motor": 0.075,
        "rate": 0.050,
        "depression": 0.026,
        "inner_plastic": learning,
    }
    return complete(params, layout=circuit("core", "side", "inward", timing=timing), **options)


def cases():
    designs = {k: complete(mode=k) for k in MODES}
    designs.update(
        {
            "positive": complete(simple=True),
            "sorted-lessons": complete(training="sorted"),
            "frozen": complete(freeze=True),
            "once": variant(params={"eye_refractory": 300}, conditions=("ordered", "late")),
            "each": complete(conditions=("ordered", "late")),
        }
    )
    for motor in (40, 65, 90, 115):
        for depression in (28, 30, 32, 34):
            designs[f"motor{motor}-ltd{depression}"] = complete(
                {"motor": motor / 1000, "depression": depression / 1000}
            )
    for tau in (300, 800, 1300):
        for eye in (34, 38, 44):
            designs[f"tau{tau}-eye{eye}"] = complete(
                {"eye": eye / 100, "motor": 0.085, "depression": 0.032, "tau": float(tau)}
            )
    for h in (1, 2, 4, 8):
        for learn in (False, True):
            designs[f"h{h}-learn{int(learn)}"] = complete(
                {"horizontal": 0.14, "motor": 0.085, "depression": 0.032, "inner_plastic": learn},
                layout=ring(h, 0 if h == 1 else 3),
            )
    for eye in (26, 30, 34):
        for o in (39, 51):
            designs[f"relay{eye}-{o}"] = regional(eye / 100, o / 100)
    for k in ("split", "interleaved"):
        for learn in (False, True):
            designs[f"relay30-{k}-learn{int(learn)}"] = regional(0.30, timing=k, learning=learn)
    return designs


if __name__ == "__main__":
    series(__doc__, SEEDS, cases(), REVISION)
