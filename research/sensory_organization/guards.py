"""Preserve changed motor contacts after B and compare exact recipient/sign quotas."""

from collections import Counter
from itertools import product
from statistics import mean

from .forecast_search import run
from .interference import CROSSES, WORLDS, score
from .interference import build as standard
from .interference import check_family as checked
from .trials import run as simulate

REVISION = "5bb4bfb9c1d3d2ae7c7edec2f8f6c9b8b21cbaea"
SEEDS = list(range(30110, 30118))
BANK = 1920
MODES = ("increased", "decreased", "changed")


def designs():
    plans = {}
    for swap in (0, 1):
        for learning in ("both", "motor"):
            common = {"swap": swap, "learning": learning}
            plans[f"{swap}-{learning}-free"] = common
            for kind, random in product(MODES, (False, True)):
                tag = kind + ("-random" if random else "")
                plans[f"{swap}-{learning}-{tag}"] = common | {
                    "guard": {"kind": kind, "since": 36, "randomize": random}
                }
    return plans


def build(seed, w, spec):
    job = standard(seed, w, spec)
    plan = job["partition"]
    if spec.get("guard"):
        plan["guard"] = spec["guard"]
        plan["compare"] = []
    elif plan["compare"]:
        plan["by_change"] = True
    job["at"] = [0, 36, 72, 108]
    job["lessons"] = job["lessons"][:108]
    return job


def count(ids):
    return Counter((i // 60, i % 60 >= 48) for i in ids)


def validate(spec, r):
    g = spec.get("guard")
    if not g:
        if "guard" in r or any("guarded_motor" in point for point in r["series"]):
            raise ValueError("unexpected memory gate")
        return 0
    history = r["guard"]
    previous, current, ids = history["past"], history["at_split"], history["selected"]
    points = {row["step"]: row for row in r["series"]}
    end = points[108]["guarded_motor"]
    if any(
        len(row) != BANK or any(not 0 <= v <= 2 for v in row) for row in (previous, current, end)
    ):
        raise ValueError("incomplete or invalid motor weights")
    if ids != sorted(set(ids)) or any(not 0 <= i < BANK or current[i] != end[i] for i in ids):
        raise ValueError("fixed contact moved or incorrect id")
    if any(
        abs(sum(row) - points[i]["change"][2]["final_sum"]) > 1e-5
        for row, i in ((previous, g["since"]), (current, 72), (end, 108))
    ):
        raise ValueError("incorrect checkpoint sum")
    kind = g["kind"]
    threshold = g.get("minimum", 0.0)
    expected = [
        i
        for i, (a, b) in enumerate(zip(previous, current, strict=True))
        if (b - a if kind == "increased" else a - b if kind == "decreased" else abs(b - a))
        > threshold
    ]
    if count(ids) != count(expected) or (not g["randomize"] and ids != expected):
        raise ValueError("wrong local or matched selection")
    return len(ids)


def check_family(seed, spec, records):
    maps = checked(seed, spec, records, factory=build)
    for row in records:
        validate(spec, row["response"])
    return maps


def capture(binary, seed, spec):
    records = [simulate(binary, build(seed, w, spec)) for w in WORLDS]
    check_family(seed, spec, records)
    return records


def describe(rows):
    result = {}
    previous = {}
    weights = {}
    for trial in rows:
        meta = trial["description"]
        seed, spec = meta["seed"], meta["spec"]
        tag = meta["name"]
        prefix = spec["swap"]
        records = trial["records"]
        panel = check_family(seed, spec, records)
        start = result.setdefault(str(seed), {})
        for w in WORLDS:
            for t in (0, 36, 72):
                k = seed, prefix, w, t
                if previous.setdefault(k, panel[w][t]) != panel[w][t]:
                    raise ValueError("different pre-refresher state")
            x = records[w]["response"].get("guard")
            if x:
                pair = x["past"], x["at_split"]
                if weights.setdefault((seed, prefix, w), pair) != pair:
                    raise ValueError("unequal weight histories")
        start[tag] = score(seed, panel, panel, 108) | {
            "fixed": mean(validate(spec, row["response"]) for row in records)
        }
        if "cross" in panel[0][108]:
            start[f"{prefix}-baseline"] = score(seed, panel, panel, 72)
            for name in (*CROSSES, "old_increased", "old_decreased"):
                mixed = {w: {108: {"responses": panel[w][108]["cross"][name]}} for w in WORLDS}
                if name == "old_both" and any(
                    v[108]["responses"] != panel[w][72]["responses"] for w, v in mixed.items()
                ):
                    raise ValueError("incorrect complete restoration")
                start[f"{prefix}-{name}"] = score(seed, panel, mixed, 108)
    means = {}
    for name in sorted({k.split("-", 1)[1] for k in next(iter(result.values()))}):
        rows = [s[f"{i}-{name}"] for s in result.values() for i in (0, 1)]
        means[name] = {k: mean(r[k] for r in rows) for k in rows[0]}
    return {"starts": result, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
