"""Confirm visual competition against removing, redirecting and retuning the inhibitory path."""

from .competition import REVISION, capture, check_family, describe, design, gated, run
from .temporal_confirmation import comparison

SEEDS = list(range(30460, 30496))
LEVELS = (104, 106, 108, 110, 112, 114, 116)
PRIMARY = {
    "lateral": ("new", "full", ("cut",)),
    "thresholds": ("new", "full", ("best_cut",)),
    "unfamiliar": ("unfamiliar", "exact", ("cut",)),
}


def chosen(**kwargs):
    args = {"threshold": 1.08, "span": 0.08, "inhibition": 0.75}
    return gated(**(args | kwargs))


def designs():
    return {
        "paired": chosen(),
        "same": chosen(opposite=False),
        "constant": chosen(span=0.0),
        "lower": design(vary=True, threshold=1.09),
        "plain": design(vary=True, threshold=1.08, image=0.925, drive=0.9, support=0.58),
        "no_motor": chosen(learn_response=False),
        "no_gate": chosen(learn_gate=False),
        "NS": chosen(program="NS"),
        "SN": chosen(program="SN"),
        **{key(t): chosen(threshold=t / 100, inhibition=0.0) for t in LEVELS},
    }


def key(t):
    return "cut" if t == 108 else f"cut_{t}"


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected visual competition panel")
    comparisons = {}
    histogram = {str(t): 0 for t in LEVELS}
    for seed, arms in x["starts"].items():
        level = max(LEVELS, key=lambda t: arms[key(t)]["new"]["full"])
        histogram[str(level)] += 1
        comparisons[seed] = arms | {"best_cut": arms[key(level)]}
    x["best_cut_levels"] = histogram
    x["primary"] = {k: comparison(comparisons, *spec) for k, spec in PRIMARY.items()}
    return x


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check_family)
