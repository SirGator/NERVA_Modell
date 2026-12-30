"""Compare four motor projections from two visual fields sharing a learned selection gate."""

from functools import cache

from sensory_organization.temporal import simulate

from .cohort import run
from .retinal_roles import summary
from .selectivity import check as verify
from .selectivity import mode, request
from .spatial import picture_bank

REVISION = "9cb4c0f96555717323f29cd54c5fb724a1551278"
SEEDS = [31100, 31106, 31111, 31117, 31123, 31129, 31134]
ROUTING = ("segregated", "blocks", "interleaved", "mixed")


def variant(first, second, routing, reverse=False, low=225, rotation=31100):
    spec = mode(low / 1000, (low + 145) / 1000, rotation=rotation)
    spec["config"]["dual"] = {"routing": routing, "reverse": reverse}
    return spec | {"first": first, "second": second}


def designs():
    out = {name: variant(name, name, "mixed") for name in ("paired", "legacy", "single", "focal")}
    for routing in ROUTING:
        for reverse in [False, True]:
            out[routing + ("-reverse" if reverse else "")] = variant(
                "paired", "legacy", routing, reverse
            )
    return out


@cache
def combine(first, second):
    a = picture_bank(first)
    b = picture_bank(second)
    return {i: tuple(a[i]) + tuple(p + 128 for p in b[i]) for i in a}


def eye(spec):
    return combine(spec["first"], spec["second"])


def check(seed, spec, records):
    return verify(seed, spec, records, eye=eye(spec))


def capture(binary, seed, spec):
    signals = eye(spec)
    records = [simulate(binary, request(seed, w, spec, eye=signals)) for w in (0, 1)]
    check(seed, spec, records)
    return records


def report(rows):
    return summary(rows, SEEDS, designs(), eye)


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
