"""Rotate the three unlabelled exposures through all 84 subsets of the recordings."""

from functools import partial
from itertools import combinations
from statistics import mean

from .foreground import INDICES, KEYS, VIEWS, raw
from .signed_onset import REVISION, SOURCES, condition, run
from .signed_onset import capture as collect
from .signed_onset import check as verify
from .trials import bank

SIGNS = KEYS[:-1]
SUBSETS = ["".join(t) for t in combinations(SIGNS, 3)]
ARMS = {"point": 0.0, "neighbors": 0.17}
capture = partial(collect, permitted=SIGNS)
check = partial(verify, permitted=SIGNS)


def designs():
    return {f"{arm}-{s}": condition(s, neighbor=w) for s in SUBSETS for arm, w in ARMS.items()}


def held_out(spec, groups=SUBSETS):
    s = spec["letters"]
    if s not in groups:
        raise ValueError("unexpected exposure group")
    return [k for k in SIGNS if k not in s]


def measure(view, record, letters):
    values = {}
    for j, s in enumerate(SOURCES):
        fields = []
        codes = []
        for k in letters:
            sample = record["tests"][j * 10 + KEYS.index(k)]
            expected = {p + 1 for p, c in raw("still")[view, k] if c[0] >= 48}
            fields.append(set(sample["signal"]) == expected)
            codes.append(tuple(sample["cue"]) == bank("still")[view, k])
        values[s] = {
            "field": sum(fields),
            "exact": sum(codes),
            "full": all(codes),
            "complete": all(fields),
        }
    return values


def summarize(views, arms=ARMS, groups=SUBSETS):
    return {
        arm: {
            s: {
                metric: mean(views[v][arm + "-" + q][s][metric] for v in VIEWS for q in groups)
                for metric in ("field", "exact", "full", "complete")
            }
            for s in SOURCES
        }
        for arm in arms
    }


def describe(rows, arms=ARMS, groups=SUBSETS):
    by_view = {}
    for row in rows:
        meta = row["description"]
        i, name, spec = meta["seed"], meta["name"], meta["spec"]
        result = check(i, spec, row["records"])
        view = VIEWS[i]
        by_view.setdefault(view, {})[name] = measure(view, result, held_out(spec, groups))
    return {"views": by_view, "means": summarize(by_view, arms, groups)}


if __name__ == "__main__":
    run(INDICES, designs(), describe, REVISION, capture, check)
