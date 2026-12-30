"""Prespecified degree-conserving organization of movement input on fresh starts."""

from itertools import product
from statistics import mean

from .estimates import estimate
from .forecast_confirmation import variants as reference
from .forecast_search import run
from .formation import REVISION, capture, check_family, describe, variant

SEEDS = list(range(30260, 30292))
PRIMARY = ("shuffle", "gain")


def variants():
    def cfg(rule="align", **kwargs):
        return variant(30239, rule, rounds=32, **kwargs)

    base = cfg()
    silent = cfg()
    silent["forecast"]["formation"]["inputs"] = [[] for _ in range(6)]
    return {
        "align": base,
        "shuffle": cfg("shuffle"),
        "random": cfg("random"),
        "gain": cfg("fixed", movement=0.16),
        "quiet": silent,
        "sham": cfg("fixed"),
        "noise": cfg(source="noise"),
        "one_image": cfg(source="i"),
        "scrambled": base | {"scrambled": True},
        "bundle": reference()["bundle"],
        "one": cfg(parts="one"),
        "four": cfg(parts="four"),
    }


def designs():
    return {
        f"{arm}-{swap}": cfg | {"swap": swap}
        for (arm, cfg), swap in product(variants().items(), (0, 1))
    }


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected formation cohort")

    def policy(s, arm, stage, k):
        return mean(s[f"{arm}-{swap}"][stage][k] for swap in (0, 1))

    means = {}
    contrasts = {}
    for arm in variants():
        means[arm] = {
            stage: {k: policy(x["means"], arm, stage, k) for k in fields}
            for stage, fields in x["means"][arm + "-0"].items()
        }
        if arm == "align":
            continue
        contrasts[arm] = {
            k: estimate(
                [
                    policy(s, "align", "400-new", k) - policy(s, arm, "400-new", k)
                    for s in x["starts"].values()
                ],
                0.975 if arm in PRIMARY and k == "both" else 0.95,
            )
            for k in ("both", "complete", "policy", "activity", "false_alarm")
        }
    structural = {}
    for arm in variants():
        if arm == "bundle":
            continue
        structural[arm] = {
            field: estimate(
                [mean(a[f"{arm}-{j}"][field] for j in (0, 1)) for a in x["anatomy"].values()]
            )
            for field in next(iter(x["anatomy"].values()))[arm + "-0"]
        }
    return x | {
        "means": means,
        "contrasts": contrasts,
        "primary": {k: contrasts[k]["both"] for k in PRIMARY},
        "structure": structural,
    }


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check_family)
