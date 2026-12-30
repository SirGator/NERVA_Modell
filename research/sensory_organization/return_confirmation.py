"""Confirm the native early response and selective switch across five future outcomes."""

from itertools import product
from statistics import mean

from .estimates import estimate
from .motor_return import BITS, REVISION, capture, check_family, describe, run, variant

SEEDS = list(range(30200, 30232))
PRIMARY = ("mixed_exposure", "mixed_reply")


def arms(swap, rule):
    def contrast(mode="bundle", **options):
        return variant(mode, swap=swap, rule=rule, **options) | {"both_times": True}

    return {
        "base": contrast(),
        "mixed_exposure": contrast("scrambled"),
        "mixed_reply": contrast(scramble=True),
        "cut": contrast(cut=True),
        "late_copy": contrast(shift=True),
        "no_prediction": contrast("frozen"),
    }


def designs():
    return {
        f"{arm}-{a}-{b}": spec for a, b in product(BITS, BITS) for arm, spec in arms(a, b).items()
    }


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected set of motor policies")

    def reduce(input_set, arm):
        return {
            stage: {
                k: mean(input_set[f"{arm}-{a}-{b}"][stage][k] for a, b in product(BITS, BITS))
                for k in metrics
            }
            for stage, metrics in input_set["base-0-0"].items()
        }

    means = {k: reduce(x["means"], k) for k in arms(0, 0)}
    panel = {n: {k: reduce(r, k) for k in means} for n, r in x["starts"].items()}
    contrasts = {}
    for arm in means:
        if arm == "base":
            continue
        contrasts[arm] = {
            k: estimate(
                [s["base"]["new"][k] - s[arm]["new"][k] for s in panel.values()],
                0.975 if arm in PRIMARY and k == "sequence" else 0.95,
            )
            for k in ("sequence", "sequence_all", "late", "policy", "conflict", "early")
        }
    return {
        "starts": x["starts"],
        "means": means,
        "contrasts": contrasts,
        "primary": {k: contrasts[k]["sequence"] for k in PRIMARY},
    }


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check_family)
