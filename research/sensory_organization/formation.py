"""Ask whether initially mixed copy contacts can form movement-selective bundles."""

from collections import Counter
from itertools import product
from statistics import mean

from .calibration import sample
from .forecast import TRAIN, bank, capture
from .forecast import check_family as actions
from .forecast_confirmation import variants
from .forecast_search import describe as behavior
from .forecast_search import run

REVISION = "95d78c0c1961717c96debf8f058447dfeac83f0a"
SEEDS = list(range(30240, 30246))


def variant(seed, rule="align", rounds=12, source="im", movement=0.115, parts="bundle", swap=0):
    setup = variants()[parts]
    inputs = (
        sample(seed)
        if source == "noise"
        else [list(bank("still")[v, k]) for v, k in product(TRAIN, source)]
    )
    cfg = setup["forecast"] | {"bundle": False, "movement": movement}
    if rule != "off":
        cfg["formation"] = {"rule": rule, "rounds": rounds, "inputs": inputs}
    return setup | {"forecast": cfg, "swap": swap}


def designs():
    # Keep stimulus identities in the plans deterministic across starts. The noise arm
    # uses the same fixed set of unrelated impulses on every graph.
    def cfg(*a, **kwargs):
        return variant(30239, *a, **kwargs)

    return {
        "off": cfg("off"),
        "sham": cfg("fixed"),
        "aligned": cfg(),
        "shuffle": cfg("shuffle"),
        "random": cfg("random"),
        "scatter": cfg("scatter"),
        "one_round": cfg(rounds=1),
        "three_rounds": cfg(rounds=3),
        "six_rounds": cfg(rounds=6),
        "long": cfg(rounds=32),
        "noise": cfg(source="noise"),
        "other": cfg(source="wghr"),
        "single": cfg(parts="one"),
        "four": cfg(parts="four"),
        "reverse": cfg(swap=1),
        "bundle": variants()["bundle"],
        **{f"gain{m}": cfg("fixed", movement=m / 1000) for m in (140, 150, 160, 170, 180, 190)},
    }


def check_graph(block):
    if len(block) != 128:
        raise ValueError("wrong number of relays")
    if any(
        len(r) != 6 or len(set(r)) != 6 or any(type(i) is not int or not 0 <= i < 16 for i in r)
        for r in block
    ):
        raise ValueError("invalid movement contact")
    return Counter(i for r in block for i in r)


def validate(cfg, value):
    before, after = value["before"], value["after"]
    if check_graph(before) != check_graph(after):
        raise ValueError("source out-degree changed")
    observed, used = value["observed"], value["used"]
    for row, q in zip(observed, cfg["inputs"], strict=True):
        if len(row) != 16 or any(type(t) is not int or not 0 <= t <= 64000 for t in row):
            raise ValueError("invalid movement recording")
        if not q and any(row):
            raise ValueError("spikes on empty input")
    if cfg["rule"] != "shuffle" and observed != used:
        raise ValueError("changed history")
    if any(
        sorted(a) != sorted(b)
        for a, b in zip(zip(*observed, strict=True), zip(*used, strict=True), strict=True)
    ):
        raise ValueError("altered activation frequency or timing")
    if len(value["accepted"]) != cfg["rounds"] or any(not 0 <= n <= 64 for n in value["accepted"]):
        raise ValueError("invalid number of local exchanges")
    if (cfg["rule"] == "fixed" or not any(value["accepted"])) and before != after:
        raise ValueError("unstable sham condition")


def check_family(seed, spec, records):
    worlds = actions(seed, spec, records)
    cfg = spec["forecast"].get("formation")
    growth = [x["response"]["forecast"].get("formation") for x in records]
    if growth[0] != growth[1] or bool(cfg) != bool(growth[0]):
        raise ValueError("contact history depends on later outcome")
    if cfg:
        validate(cfg, growth[0])
    return worlds


def structure(data):
    def purity(rows):
        counts = [sum(i < 8 for i in r) for r in rows]
        return mean(x in (0, 6) for x in counts), mean(max(x, 6 - x) for x in counts)

    initial, first = purity(data["before"])
    final, last = purity(data["after"])
    return {
        "initial": initial,
        "bundled": final,
        "before": first,
        "after": last,
        "exchanges": sum(data["accepted"]),
        "observed": sum(any(t) for t in data["observed"]),
    }


def describe(rows):
    report = behavior(rows)
    starts = {}
    references = {}
    for trial in rows:
        meta = trial["description"]
        name, s = meta["name"], meta["seed"]
        growth = trial["records"][0]["response"]["forecast"].get("formation")
        if growth:
            if references.setdefault(s, growth["before"]) != growth["before"]:
                raise ValueError("different initial copy contacts")
            starts.setdefault(str(s), {})[name] = structure(growth)
    report["anatomy"] = starts
    return report


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
