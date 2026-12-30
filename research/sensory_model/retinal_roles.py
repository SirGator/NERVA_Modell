"""Rotate learned actions through all signs with five equally sized retinal measurements."""

from statistics import mean

from sensory_organization.temporal import simulate

from .cohort import run
from .selectivity import check as verify
from .selectivity import letters, measure, mode, request
from .spatial import LAYOUTS, picture_bank

REVISION = "9d07bae14dca271ba5a866632fbb16c6c6b3be9f"
SEEDS = list(range(31100, 31135))


def designs():
    return {k: mode(0.225, 0.37, rotation=SEEDS[0]) | {"retina": k} for k in LAYOUTS}


def check(seed, spec, records):
    return verify(seed, spec, records, eye=picture_bank(spec["retina"]))


def capture(binary, seed, spec):
    eye = picture_bank(spec["retina"])
    rows = [simulate(binary, request(seed, w, spec, eye=eye)) for w in (0, 1)]
    check(seed, spec, rows)
    return rows


def summary(rows, seeds, layouts, electrodes):
    starts = {}
    groups = {}
    assignments = {}
    for row in rows:
        meta = row["description"]
        n, k, spec = meta["seed"], meta["name"], meta["spec"]
        eye = electrodes(spec)
        z = verify(n, spec, row["records"], eye=eye)
        value, by_sign = measure(n, spec, z, eye=eye)
        key = str(n)
        if k in starts.setdefault(key, {}) or assignments.setdefault(
            key, letters(n, spec)
        ) != letters(n, spec):
            raise ValueError("unmatched or repeated letter assignments")
        starts[key][k] = value
        groups.setdefault(key, {})[k] = by_sign
    if list(starts) != list(map(str, seeds)) or any(
        set(s) != set(layouts) for s in starts.values()
    ):
        raise ValueError("incomplete rotation or measurement")
    means = {
        k: {m: mean(s[k][m] for s in starts.values()) for m in tests}
        for k, tests in next(iter(starts.values())).items()
    }
    return {"starts": starts, "means": means, "by_sign": groups, "assignments": assignments}


def report(rows):
    return summary(rows, SEEDS, designs(), lambda spec: picture_bank(spec["retina"]))


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
