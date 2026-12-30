"""Prespecified visual action consequences with both motor policies on fresh graphs."""

from itertools import product
from statistics import mean

from .estimates import estimate
from .forecast import topology
from .forecast_search import describe, run

REVISION = "889c4aa45d8f75ef24cc956eb700752d9891e417"
SEEDS = list(range(30040, 30072))
PRIMARY = ("scrambled", "mix1")


def variants():
    def model(parts=2, **options):
        return topology(parts, actuation=1.1, integration=3600.0, **options) | {
            "feedback": [3450, 3650, 3850, 4050]
        }

    return {
        "bundle": model(),
        "scrambled": model() | {"scrambled": True},
        "mix1": model(exchange=1),
        "mix2": model(exchange=2),
        "mix3": model(exchange=3),
        "gain": model(exchange=1, movement=0.138),
        "frozen": model(frozen=True),
        "late": model(copy_delay=10400),
        "no_context": model() | {"no_context": True},
        "no_feedback": model() | {"feedback": [None]},
        "one": model(1),
        "four": model(4),
    }


def designs():
    return {
        f"{arm}-{swap}": cfg | {"swap": swap}
        for (arm, cfg), swap in product(variants().items(), (0, 1))
    }


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected forecast confirmation")
    fields = next(iter(x["means"].values()))["400-new"]

    def both_policies(start, name, stage, key):
        return mean(start[f"{name}-{swap}"][stage][key] for swap in (0, 1))

    means = {}
    contrasts = {}
    for arm in variants():
        means[arm] = {
            stage: {k: both_policies(x["means"], arm, stage, k) for k in fields}
            for stage in ("400-new", "400-seen", "10400-new", "10400-seen")
        }
        if arm == "bundle":
            continue
        contrasts[arm] = {
            k: estimate(
                [
                    both_policies(s, "bundle", "400-new", k) - both_policies(s, arm, "400-new", k)
                    for s in x["starts"].values()
                ],
                0.975 if arm in PRIMARY and k == "both" else 0.95,
            )
            for k in ("both", "complete", "policy", "activity", "false_alarm")
        }
    return {
        "starts": x["starts"],
        "means": means,
        "contrasts": contrasts,
        "primary": {k: contrasts[k]["both"] for k in PRIMARY},
    }


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION)
