"""Compare coincidence at individual cells against the same sensory delay budget."""

from .order_calibration import series
from .survey import BASE, ring

REVISION = "97a96fb521709ad77ea85d13f7f9aba172b3bfe2"
SEEDS = list(range(29062, 29068))
MODES = ("direct", "midpoint", "per_cell", "per_contact")


def variant(
    delay=1200,
    mode="per_contact",
    matched=True,
    params=None,
    layout=None,
    conditions=("ordered", "flat"),
    **options,
):
    circuit = (layout or ring(1)) | {
        "afferent_timing": mode,
        "spread_us": delay if mode != "direct" else 0,
        "matched_outputs": matched,
    }
    settings = BASE | {
        "eye": 0.40,
        "horizontal": 0.07,
        "motor": 0.11,
        "rate": 0.06,
        "depression": 0.03,
        "inner_plastic": False,
        "pair_tau": 15000.0,
        "tau": 500.0,
        "tau_motor": 9000.0,
    }
    return {
        "delay": delay,
        "layout": circuit,
        "settings": settings | (params or {}),
        "conditions": list(conditions),
        **options,
    }


def cases():
    designs = {}
    for mode in MODES:
        for matched in (False, True):
            tag = "equal" if matched else "independent"
            designs[f"{mode}-{tag}"] = variant(mode=mode, matched=matched)
    for k, v in {
        "short-tau": {"pair_tau": 3000.0},
        "long-tau": {"pair_tau": 60000.0},
        "fast": {"tau": 300.0},
        "slow": {"tau": 900.0},
        "strong": {"motor": 0.13, "rate": 0.10, "depression": 0.05},
        "light": {"motor": 0.085, "rate": 0.055, "depression": 0.025},
        "compact": {"eye": 0.35, "motor": 0.13, "rate": 0.09, "depression": 0.045},
        "sharp": {"eye": 0.47},
        "unbalanced": {"rate": 0.075, "depression": 0.034},
        "balanced": {"rate": 0.075, "depression": 0.0375},
        "learning": {"inner_plastic": True},
        "recurrent": {"inner_plastic": True, "horizontal": 0.14},
        "fixed": {"horizontal": 0.14},
        "no-recurrence": {"horizontal": 0.0},
        "no-teacher-learning": {"motor_plastic": False},
    }.items():
        designs[k] = variant(params=v)
    for d in (600, 900, 1500, 1800):
        designs[f"delay-{d}"] = variant(delay=d)
    designs["simple"] = variant(simple=True)
    designs["flat-training"] = variant(flat_lessons=True)
    designs["frozen"] = variant(freeze=True)
    return designs


if __name__ == "__main__":
    series(__doc__, SEEDS, cases(), REVISION)
