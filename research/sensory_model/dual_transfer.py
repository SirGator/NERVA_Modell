"""Fixed motor projection across new groups of the old and two more alphabets."""

from functools import cache
from itertools import islice

from sensory_organization.temporal import simulate

from .cohort import run
from .dual_pilot import REVISION, combine, variant
from .dual_pilot import SEEDS as PILOT
from .glyph_field import electrodes
from .glyph_inputs import ALPHABETS, CHECKSUM
from .glyph_roles import STARTS
from .retinal_roles import SEEDS as OLD
from .retinal_roles import summary
from .selectivity import SIGNS, request
from .selectivity import check as verify

GROUPS = {SIGNS: [n for n in OLD if n not in PILOT]}
GROUPS.update({k: list(range(n, n + 35)) for k, n in zip(ALPHABETS, STARTS, strict=True)})
SEEDS = [n for group in GROUPS.values() for n in group]
NAMES = ("clone", "selected", "flipped")


def designs():
    return {
        k: variant(
            "paired", "paired" if k == "clone" else "legacy", "segregated", k == "selected", 260
        )
        | {"images": CHECKSUM}
        for k in NAMES
    }


def lesson(seed, spec):
    for k, seeds in GROUPS.items():
        if seed in seeds:
            return spec | {"rotation": OLD[0] if k == SIGNS else seeds[0], "group": k}
    raise ValueError("unapproved rotation")


@cache
def paired(k, other):
    if k == SIGNS:
        return combine("paired", other)
    a = electrodes(k, "paired")
    b = electrodes(k, other)
    return {i: tuple(a[i]) + tuple(p + 128 for p in b[i]) for i in a}


def eye(spec):
    return paired(spec["group"], spec["second"])


def check(seed, spec, records):
    full = lesson(seed, spec)
    return verify(seed, full, records, eye=eye(full))


def capture(binary, seed, spec):
    full = lesson(seed, spec)
    bank = eye(full)
    records = [simulate(binary, request(seed, w, full, eye=bank)) for w in (0, 1)]
    check(seed, spec, records)
    return records


def prepared(rows):
    for row in rows:
        meta = row["description"]
        yield row | {"description": meta | {"spec": lesson(meta["seed"], meta["spec"])}}


def report(rows):
    feed = iter(prepared(rows))
    results = {}
    differences = {}
    for group, seeds in GROUPS.items():
        results[group] = summary(islice(feed, len(seeds) * len(NAMES)), seeds, NAMES, eye)
        averages = results[group]["means"]
        differences[group] = {k: averages["selected"][k] - v for k, v in averages["clone"].items()}
    if next(feed, None) is not None:
        raise ValueError("extra data")
    return {
        "groups": results,
        "means": differences,
        "passed": all(d["balanced"] >= 0.01 - 1e-12 for d in differences.values()),
    }


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
