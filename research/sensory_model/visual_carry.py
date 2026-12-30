"""Compare direct and accumulated native weights under crossed visual learning histories."""

from collections import Counter
from itertools import product

from . import visual_hemispheres as study
from .cohort import batches, run

REVISION = "7aff6d19920b03f7cd4347f2cbb1ed094f410a62"
SEEDS = list(range(31900, 31924))
GRAPHS = ("native", "h4_clusters")
MODES = {"direct": "Three", "carry": "ThreeAccumulated"}
GROUPS = tuple(f"{p}_{g}" for p, g in product(study.base.PROFILE, GRAPHS))
READOUTS = ("core", "motor", "keys")


def designs():
    graphs = study.layouts()
    return {
        f"{profile}_{layout}_{mode}": study.specification(profile, graphs[layout])
        | {"rule": rule, "neuromodulation": True}
        for profile, layout in product(study.base.PROFILE, GRAPHS)
        for mode, rule in MODES.items()
    }


def compare(direct, carry):
    if any(
        direct[k] != carry[k]
        for k in ("seed", "architecture", "sensor", "config", "graph", "initial")
    ):
        raise ValueError("the two storage modes must start from the same model")
    x, y = direct["interference"], carry["interference"]
    if x["parts"] != y["parts"] or x["layout"] != y["layout"]:
        raise ValueError("different partition")
    diff = Counter()
    for order in study.ORDERS:
        if x[order]["none"] != y[order]["none"]:
            raise ValueError("storage changed the control without weight learning")
        for arm in study.HISTORIES:
            first, second = (v[order][arm] for v in (x, y))
            if [r[0] for block in first["history"] for r in block] != [
                r[0] for block in second["history"] for r in block
            ]:
                raise ValueError("different training inputs")
        a, b = x[order]["both"], y[order]["both"]
        for mode, item in (("direct", a), ("carry", b)):
            diff[mode + "_updates"] += sum(row[3] for block in item["history"] for row in block)
            diff[mode + "_changed"] += sum(
                u != v for u, v in zip(direct["initial"], item["weights"], strict=True)
            )
        diff["weights"] += sum(u != v for u, v in zip(a["weights"], b["weights"], strict=True))
        for i, (l, r) in enumerate(zip(a["trials"], b["trials"], strict=True)):
            if (l["input"], l["start"], l["end"]) != (r["input"], r["start"], r["end"]):
                raise ValueError("different probe or window")
            if i == 12:
                if l != r or l["input"] or any(l[k] for k in READOUTS):
                    raise ValueError("unexpected response to the blank probe")
                continue
            for key in ("motor", "core"):
                diff[key] += set(map(tuple, l[key])) != set(map(tuple, r[key]))
                diff[key + "_counts"] += Counter(c for c, t in l[key]) != Counter(
                    c for c, t in r[key]
                )
            diff["keys"] += set(l["keys"]) != set(r["keys"])
    return diff


def outcome(direct, carry):
    return {
        "direct": study.outcomes(direct),
        "carry": study.outcomes(carry),
        "difference": compare(direct, carry),
    }


def decisions(starts):
    out = {}
    for label in GROUPS:
        matched = [v[label] for v in starts.values()]

        def deltas(phase, key, paired=matched):
            return [
                d["carry"][phase + "_core"][key] - d["direct"][phase + "_core"][key] for d in paired
            ]

        first = deltas("first", "exact")
        wins = sum(n > 0 for n in first)
        acquired = sum(deltas("first", "changed"))
        second = sum(deltas("second", "exact"))
        total = len(matched) * 12
        summary = {
            "first_gains": first,
            "wins": wins,
            "gain": sum(first),
            "acquired": acquired,
            "second": second,
            "preservation": sum(first) * 100 >= 5 * total
            and wins >= 12
            and min(acquired, second) * 100 >= -3 * total,
        }
        for f in READOUTS:
            n = sum(d["difference"][f] > 0 for d in matched)
            summary[f] = {"starts": n, "frequent": n >= 12}
        out[label] = summary
    return out


def report(rows):
    starts = {}
    totals = {}
    for seed, group in batches(rows):
        items = {r["description"]["name"]: r["records"]["response"] for r in group}
        if len(items) != len(group) or set(items) != set(designs()):
            raise ValueError("missing or duplicate condition")
        starts[str(seed)] = values = {}
        for label in GROUPS:
            pair = outcome(items[label + "_direct"], items[label + "_carry"])
            values[label] = pair
            totals.setdefault(label, {"direct": {}, "carry": {}, "difference": Counter()})
            for mode in MODES:
                for key, counts in pair[mode].items():
                    totals[label][mode].setdefault(key, Counter()).update(counts)
            totals[label]["difference"].update(pair["difference"])
    if list(starts) != list(map(str, SEEDS)):
        raise ValueError("unexpected start sequence")
    return {"starts": starts, "means": totals, "decisions": decisions(starts)}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, study.capture, study.check)
