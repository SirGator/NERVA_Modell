"""Compare a threshold shift and a weight cap on the very same learned histories."""

from collections import Counter
from itertools import product

from . import question_memory, question_recall, question_shift
from .cohort import batches, run
from .question_shift_confirmation import REVISION

SEEDS = list(range(31580, 31604))
FIELDS = ("correct", "internal", "transfer")
VIEWS = ("zoom2", "joint", "bold")
SUFFIXES = ("shift", "cap")


def designs():
    shifted = question_shift.designs({"target": [{"gate": 0.0, "prediction": 0.55}]})
    capped = question_recall.designs()
    return {
        f"{k}-{mode}": p if mode == "shift" else capped[k + "-q130"]
        for k, p in shifted.items()
        for mode in SUFFIXES
    }


def method(spec):
    return question_shift if "threshold_probes" in spec else question_memory


def capture(binary, seed, spec):
    return method(spec).capture(binary, seed, spec)


def check(seed, spec, records):
    return method(spec).check(seed, spec, records)


def state(response):
    return {
        k: v for k, v in response.items() if k not in ("threshold_probes", "retrieval", "tests")
    }


def join(n, shift, cap):
    """Match both worlds, including every plastic contact and every training spike."""
    for a, b in zip(shift["records"], cap["records"], strict=True):
        x, y = a["response"], b["response"]
        if state(x) != state(y) or y["retrieval"]["weights"][1] != x["weights"][1]:
            raise ValueError("the learned state or the motor connections differ")

    def labels(entry):
        spec = entry["description"]["spec"]
        return question_memory.labels_by_step(n, spec, check(n, spec, entry["records"]))

    main, other = labels(shift), labels(cap)
    if any(main[s] != other[s] for s in ("96", "192")):
        raise ValueError("different pre-intervention trajectories")
    return main | {"q130": other["288"]}


def identify(a, b, field):
    s, c = [question_shift.metrics(a, b, t, field) for t in ("g0p55", "q130")]
    left, right = s["returned"], c["returned"]
    panel = (1 << (9 if field == "transfer" else 18)) - 1
    return {
        "initial": s["initial"],
        "eligible": s["eligible"],
        "shift_only": left & ~right,
        "cap_only": right & ~left,
        "shared": left & right,
        "neither": panel & ~(left | right),
        **{
            f"{kind}_{key}": r[key]
            for kind, r in zip(SUFFIXES, (s, c), strict=True)
            for key in ("simple", "new", "joint", "both")
        },
    }


def tally(rows):
    groups = {}
    for order, field in product(question_recall.ORDERS, FIELDS):
        a, b = [rows[f"target-{order}-{k}"] for k in question_recall.HISTORIES]
        cases = identify(a, b, field)
        per_view = 3 if field == "transfer" else 6
        for i, v in enumerate(VIEWS):
            block = {
                k: ((x >> (i * per_view)) & ((1 << per_view) - 1)).bit_count()
                for k, x in cases.items()
            }
            for name in ("all", order, v):
                groups.setdefault(name, {}).setdefault(field, Counter()).update(block)
    return groups


def decisions(counts):
    def score(group, a, b=None):
        values = [p[group]["correct"] for p in counts.values()]
        d = [v[a] - v.get(b, 0) for v in values]
        gain = sum(d)
        wins = sum(int(t > 0) for t in d)
        cases = len(d) * (36 if group == "all" else 12)
        return {
            "gain": gain,
            "wins": wins,
            "cases": cases,
            "passed": wins >= 12 and gain * (10 if b else 20) >= cases,
        }

    return {
        "shift_only": score("all", "shift_only"),
        "cap_only": score("all", "cap_only"),
        "bold": score("bold", "shift_only", "cap_only"),
        "joint": score("joint", "cap_only", "shift_only"),
    }


def summarize(starts):
    counts = {n: tally(group) for n, group in starts.items()}
    means = {}
    for stats in counts.values():
        for group, metrics in stats.items():
            for field, values in metrics.items():
                means.setdefault(group, {}).setdefault(field, Counter()).update(values)
    return {"counts": counts, "means": means, "decisions": decisions(counts)}


def report(rows):
    starts = {}
    for n, group in batches(rows):
        entries = {item["description"]["name"]: item for item in group}
        if len(entries) != len(group) or set(entries) != set(designs()):
            raise ValueError("incomplete or duplicated comparison")
        starts[str(n)] = {
            name: join(n, entries[name + "-shift"], entries[name + "-cap"])
            for name in (k.removesuffix("-shift") for k in entries if k.endswith("-shift"))
        }
    if list(starts) != list(map(str, SEEDS)):
        raise ValueError("unexpected starts")
    return {"starts": starts} | summarize(starts)


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
