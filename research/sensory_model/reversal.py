"""Train two opposite visual selections and return to the first in the same graph."""

from statistics import mean

from sensory_organization.forecast_search import run
from sensory_organization.temporal import assess

from .omission import joint
from .retention import capture, check, condition, metrics

REVISION = "c4e626d8a8329302f1b15b7ad7c27672c7bbffb6"
SEEDS = list(range(30691, 30695))


def practice(program, *, support=0.92, strength=0.44, delay=7400, every=1):
    spec = condition(program, every=every)
    cfg = spec["config"]
    cfg["support"] = support
    cfg["regulator"]["practice"] = {"strength": strength, "delay": delay}
    return spec


def designs():
    n = "SSNNNN"
    plans = {
        "former": condition(n, every=1),
        "neutral": practice(n, support=0.58, strength=0.0),
        "support": practice(n, strength=0.0),
        "guard": practice(n, support=0.58),
        "both": practice(n),
        "before": practice(n, delay=7399),
        "after": practice(n, delay=7401),
        "early": practice(n, delay=7300),
        "low": practice(n, support=0.78, strength=0.32),
        "mid": practice(n, support=0.87, strength=0.41),
        "high": practice(n, support=1.0, strength=0.53),
        "narrow": practice(n, strength=0.48),
        "free": practice(n, every=None),
        "sparse": practice(n, every=12),
        "unchanged": practice("S" * 10),
        "return": practice(n + "SSSS"),
        "original": practice("SS"),
        "fresh": practice("NN"),
        "motor": practice("SSMMMM"),
        "motor_return": practice("SSMMMMSSSS"),
    }
    for j in (1, 2, 3, 6):
        plans["reverse" + str(j)] = practice("SS" + "N" * j)
    for j in (1, 2, 3):
        plans["recover" + str(j)] = practice(n + "S" * j)
    return plans


def activity(records):
    # Both meanings, 48 exercises per block. The presented sign is at
    # either 2400 or 3600 us and a positive lesson also has a demonstration.
    blocks = [
        {"taught": 0, "unpaired": 0, "other": 0, "off_time": 0}
        for _ in range(len(records[0]["response"]["training"]) // 48)
    ]
    for row in records:
        for i, trial in enumerate(row["response"]["training"]):
            b = blocks[i // 48]
            t = {at: int(x, 16) for at, x in trial["events"]}
            position = int(2401 not in t)
            spike = t.get(7401, 0) >> 192
            key = "taught" if 6201 in t else "unpaired"
            b[key] += (spike >> (16 * position) & 65535).bit_count()
            b["other"] += (spike >> (16 * (position ^ 1)) & 65535).bit_count()
            b["off_time"] += sum(
                (x >> 192 & 0xFFFFFFFF).bit_count() for at, x in t.items() if at != 7401
            )
    return blocks


def describe(rows):
    results = {}
    activity_by_seed = {}
    for row in rows:
        meta = row["description"]
        n = meta["seed"]
        name = meta["name"]
        values, probes = check(n, meta["spec"], row["records"])
        scores = metrics(n, values, probes)
        scores["reverse_transfer"] = assess(n, values[::-1], probes)["unfamiliar"]["exact"]
        scores["reverse_inside"] = joint(n, values[::-1], probes)["exact"]
        results.setdefault(str(n), {})[name] = scores
        activity_by_seed.setdefault(str(n), {})[name] = activity(row["records"])
    means = {
        k: {m: mean(s[k][m] for s in results.values()) for m in fields}
        for k, fields in next(iter(results.values())).items()
    }
    return {"starts": results, "means": means, "training": activity_by_seed}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
