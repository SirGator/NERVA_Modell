"""Permute the same 36 A and 12 B lessons without changing the order within either stream."""

from itertools import product
from statistics import mean

from .forecast_search import run
from .interference import REVISION, WORLDS, score
from .interference import build as standard
from .interference import check_family as checked
from .trials import run as simulate

SEEDS = list(range(30100, 30108))


def designs():
    return {
        f"{swap}-{learning}-{width}-{first}": {
            "swap": swap,
            "learning": learning,
            "width": width,
            "first": first,
        }
        for swap, learning, width, first in product(
            (0, 1), ("both", "motor"), (1, 2, 3, 4, 6, 12), ("a", "b")
        )
    }


def order(width, first):
    if width not in (1, 2, 3, 4, 6, 12) or first not in ("a", "b"):
        raise ValueError("unbalanced sequence")
    indices = []
    for j in range(0, 12, width):
        a = list(range(3 * j, 3 * (j + width)))
        b = list(range(36 + j, 36 + j + width))
        indices.extend(a + b if first == "a" else b + a)
    return indices


def build(seed, world, spec):
    job = standard(seed, world, spec)
    job["partition"]["compare"] = []
    tail = job["lessons"][72:]
    job["lessons"][72:] = [tail[i] for i in order(spec["width"], spec["first"])]
    job["at"] = [0, 36, 72, 84, 96, 108, 120]
    return job


def check_family(seed, spec, records):
    return checked(seed, spec, records, factory=build)


def capture(binary, seed, spec):
    records = [simulate(binary, build(seed, w, spec)) for w in WORLDS]
    check_family(seed, spec, records)
    return records


def describe(rows):
    runs = {}
    matched = {}
    for row in rows:
        meta = row["description"]
        spec, seed = meta["spec"], meta["seed"]
        panels = check_family(seed, spec, row["records"])
        for w, step in product(WORLDS, (0, 36, 72)):
            point = panels[w][step]
            if matched.setdefault((seed, spec["swap"], w, step), point) != point:
                raise ValueError("different pre-refresher state")
        series = {str(t): score(seed, panels, panels, t) for t in (72, 84, 96, 108, 120)}
        runs.setdefault(str(seed), {})[meta["name"]] = series
    means = {}
    for name in sorted({k.split("-", 1)[1] for k in next(iter(runs.values()))}):
        rows = [s[f"{i}-{name}"] for s in runs.values() for i in (0, 1)]
        means[name] = {t: {f: mean(x[t][f] for x in rows) for f in v} for t, v in rows[0].items()}
    return {"starts": runs, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
