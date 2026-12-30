"""Cross the direction of local motion with the order of six unlabeled exposures."""

from collections import Counter
from functools import cache
from itertools import product

from sensory_organization.alignment import shift
from sensory_organization.foreground import VIEWS, compress, raw
from sensory_organization.temporal import same_config
from sensory_organization.trials import bank, digest

from .cohort import batches, run
from .model import compute, field
from .spatial import signed

REVISION = "9b0a62ed14b17691fc87451850e8c4f723879795"
PLACES = ("base", "zoom", "move", "zoom2", "joint", "bold")
MOVES = tuple(product((-1, 1), repeat=2))
SEEDS = list(range(len(MOVES)))
CASES = tuple(product(("stimuli", "still"), VIEWS, "imcxwghry"))


def designs():
    return {
        label + "-" + order: {
            "regions": {"width": width, "minimum": 8, "radius": radius, "mode": mode},
            "reverse": order == "back",
        }
        for order in ["front", "back"]
        for label, width, radius, mode in [
            ("local", 4, 1, "local"),
            ("global", 4, 1, "global"),
            ("blocked", 4, 1, "blocked"),
            ("compact", 4, 0, "local"),
            ("wide", 8, 1, "local"),
            ("isolated", 8, 0, "local"),
        ]
    }


@cache
def panel(n):
    rows = [shift(raw(src)[v, k], *MOVES[n]) for src, v, k in CASES]
    return rows + [[], rows[0]]


def trial(n, spec):
    order = PLACES[::-1] if spec["reverse"] else PLACES
    request = field([raw("stimuli")[v, "h"] for v in order], panel(n))
    request["settings"]["regions"] = spec["regions"]
    return request


def capture(binary, seed, spec):
    request = trial(seed, spec)
    out = compress(compute(binary, "--foreground", request))
    rows = [{"request": digest(request), "response": out}]
    check(seed, spec, rows)
    return rows


def check(n, spec, records):
    (row,) = records
    request = trial(n, spec)
    r = row["response"]
    if row["request"] != digest(request) or not same_config(r["settings"], request["settings"]):
        raise ValueError("unapproved regional motion task")
    if len(r["exposure"]) != len(PLACES) or len(r["tests"]) != len(CASES) + 2:
        raise ValueError("missing image or exposure")
    if (
        r["tests"][0] != r["tests"][-1]
        or any(r["tests"][-2].values())
        or any(x["changes"] for x in r["tests"])
    ):
        raise ValueError("changed prediction during a frozen probe")
    return r


def metrics(n, z):
    results = {}
    for (source, v, k), sample in zip(CASES, z["tests"][:-2], strict=True):
        expected = set(signed(shift(raw("still")[v, k], *MOVES[n])))
        observed = set(sample["signal"])
        exact = tuple(sample["cue"]) == bank("still")[v, k]
        results[f"{source}-{v}-{k}"] = {
            "exact": exact,
            "field": observed == expected,
            "lost": len(expected - observed),
            "added": len(observed - expected),
            "passed": exact and observed == expected,
        }
    return results


def learned(z):
    return {
        (p, sign): w
        for (p, sign), w in zip(product(z["pixels"], range(2)), z["weights"], strict=True)
        # Native f32 rounds the initial 0.0001 slightly down.
        if w > 0.0001
    }


def report(rows):
    by_move = {}
    totals = {}
    order = {}
    previous = {}
    for n, block in batches(rows):
        signatures = {}
        measured = {}
        states = {}
        for item in block:
            meta = item["description"]
            k = meta["name"]
            z = check(n, meta["spec"], item["records"])
            regions = meta["spec"]["regions"]
            budget = regions["width"], regions["radius"]
            counts = (z["cells"], z["contacts"], z["pixels"])
            if signatures.setdefault(budget, counts) != counts:
                raise ValueError("unequal graph sizes within a comparison")
            state = learned(z)
            if previous.setdefault(k, state) != state:
                raise ValueError("different field learned with a changed set of probes")
            states[k] = state
            measured[k] = metrics(n, z)
            summary = totals.setdefault(k, {"stimuli": Counter(), "still": Counter()})
            for name, values in measured[k].items():
                summary[name.split("-")[0]].update(values)
        by_move[str(n)] = measured
        for key in ("local", "global", "blocked", "compact", "wide", "isolated"):
            a, b = (states[key + "-" + o] for o in ("front", "back"))
            different = sum(a.get(i) != b.get(i) for i in a.keys() | b.keys())
            if order.setdefault(key, different) != different:
                raise ValueError("inconsistent order effect")
    return {"moves": by_move, "means": totals, "changed": order}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
