"""Confirm recovered triggers and learned inhibition with and without predefined bundles."""

from itertools import product
from statistics import mean

from .estimates import estimate
from .formation_confirmation import variants as formation
from .inhibition import REVISION, capture, check_family, describe, design, run

SEEDS = list(range(30320, 30352))
PRIMARY = {
    "learning": ("local", "frozen"),
    "motor": ("local", "feedback"),
    "growth": ("formed", "shuffle"),
}
COVERAGE = 1 - 0.05 / len(PRIMARY)


def arms(swap, rule):
    def cfg(group=None, **options):
        spec = design(swap=swap, rule=rule, **options)
        if group:
            spec["forecast"] = formation()[group]["forecast"] | {"test_delays": [400]}
        return spec

    return {
        "local": cfg(),
        "frozen": cfg(frozen=True),
        "cross": cfg(cross=True),
        "feedback": cfg(frozen=True, keep_collateral=True),
        "formed": cfg("align"),
        "formed_feedback": cfg("align", frozen=True, keep_collateral=True),
        "shuffle": cfg("shuffle"),
        "gain": cfg("gain"),
    }


def designs():
    return {
        f"{arm}-{a}-{b}": spec
        for a, b in product((0, 1), repeat=2)
        for arm, spec in arms(a, b).items()
    }


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(designs()):
        raise ValueError("unexpected panel")

    def reduce(table, arm):
        return {
            stage: {
                k: mean(table[f"{arm}-{i}-{j}"][stage][k] for i, j in product((0, 1), repeat=2))
                for k in metrics
            }
            for stage, metrics in table["local-0-0"].items()
        }

    means = {k: reduce(x["means"], k) for k in arms(0, 0)}
    paired = {s: {k: reduce(t, k)["new"] for k in means} for s, t in x["starts"].items()}
    comparisons = PRIMARY | {
        "crossed": ("local", "cross"),
        "strength": ("formed", "gain"),
        "bundles": ("formed", "local"),
        "formed_motor": ("formed", "formed_feedback"),
    }
    contrasts = {
        name: {
            k: estimate(
                [s[first][k] - s[second][k] for s in paired.values()],
                COVERAGE if k == "sequence" and name in PRIMARY else 0.95,
            )
            for k in ("sequence", "sequence_all", "early", "policy", "16000-quiet", "16000-switch")
        }
        for name, (first, second) in comparisons.items()
    }
    return {
        "starts": x["starts"],
        "means": means,
        "contrasts": contrasts,
        "primary": {k: contrasts[k]["sequence"] for k in PRIMARY},
    }


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check_family)
