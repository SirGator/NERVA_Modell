"""Identify the projections that carry a training advantage after interference."""

from collections import defaultdict
from statistics import mean

from sensory_organization.forecast_search import run
from sensory_organization.temporal import inspect, simulate
from sensory_organization.trials import digest

from .reacquisition import PANEL, measures, prefix
from .retention import GROUPS, job, verify_limits
from .reversal import practice

REVISION = "68be8eef1e39746d2592a1e35903780cae16f4bf"
SEEDS = list(range(31000, 31004))
HISTORY = {"rule": "SSNNNN", "opposite": "NNNNNN", "motor": "SSMMMM", "alternate": "MMMMMM"}
PAIRS = (("rule", "opposite"), ("motor", "alternate"))
BANKS = {
    "gate": ["gate"],
    "prediction": ["prediction"],
    "motor": ["motor"],
    "both": ["gate", "prediction"],
}
AT = 288
TIMES = (-192, 0, 72, 96, 144)


def designs():
    variants = {}
    for pair in PAIRS:
        for i, k in enumerate(pair):
            old = practice(HISTORY[k] + "SSS")
            variants[k] = old | {"donor": None, "banks": []}
            for h in BANKS if k in PAIRS[0] else ("motor", "both"):
                variants[k + "-" + h] = old | {"donor": HISTORY[pair[1 - i]], "banks": BANKS[h]}
    return variants


def request(n, w, spec):
    setup = job(n, w, spec)
    setup["observe"] = [AT + t for t in TIMES[:-1]]
    setup["probes"] = [setup["probes"][i] for i in PANEL]
    if spec["donor"] is not None:
        donor = job(n, w, spec | {"program": spec["donor"]})
        for x, y in zip(setup["lessons"][:AT], donor["lessons"], strict=True):
            if x | {"effect": y["effect"]} != y:
                raise ValueError("the donor saw a different image")
        setup["exchange"] = {
            "effects": [q["effect"] for q in donor["lessons"]],
            **{k: k in spec["banks"] for k in GROUPS},
        }
    return setup


def inspect_boundary(request, z):
    if ("exchange" in request) != ("exchange" in z):
        raise ValueError("missing or unexpected contact exchange")
    if "exchange" not in request:
        return
    info = z["exchange"]
    flags = [request["exchange"][k] for k in GROUPS]
    if info["step"] != AT or flags != info["selected"]:
        raise ValueError("changed timing or direction")
    after = z["trajectory"][1]
    if after["step"] != AT:
        raise ValueError("exchange was not measured before relearning")
    for take, old, src, new, edits in zip(
        flags, info["before"], info["source"], after["weights"], info["changed"], strict=True
    ):
        if new != (src if take else old) or edits != sum(
            a != b for a, b in zip(old, new, strict=True)
        ):
            raise ValueError("unexpected contact replacement")


def check(n, spec, records):
    histories = []
    for w, r in zip((0, 1), records, strict=True):
        setup = request(n, w, spec)
        if digest(setup) != r["request"]:
            raise ValueError("different demonstrations")
        z = r["response"]
        inspect_boundary(setup, z)
        verify_limits(setup, z)
        last = inspect(setup, z)
        states = {}
        for t, reading in zip(TIMES[:-1], z["trajectory"], strict=True):
            if reading["step"] != t + AT:
                raise ValueError("missing diagnostic copy")
            part = prefix(z, reading)
            verify_limits(setup | {"lessons": setup["lessons"][: t + AT]}, part)
            states[t] = inspect(setup | {"lessons": []}, part | {"training": []})
        histories.append(states | {TIMES[-1]: last})
    return histories


def capture(binary, seed, spec):
    records = [simulate(binary, request(seed, w, spec)) for w in range(2)]
    check(seed, spec, records)
    return records


def verify_pair(group, name):
    recipient, method = name.split("-")
    donor = next(x for pair in PAIRS if recipient in pair for x in pair if x != recipient)
    same = "motor" if recipient in PAIRS[0] else "both"
    for w in (0, 1):
        parent, other, z = (group[k]["records"][w]["response"] for k in (recipient, donor, name))
        if (
            z["exchange"]["before"] != parent["trajectory"][1]["weights"]
            or z["exchange"]["source"] != other["trajectory"][1]["weights"]
            or z["trajectory"][0] != parent["trajectory"][0]
            or z["training"][:AT] != parent["training"][:AT]
            or z["boundaries"][:AT] != parent["boundaries"][:AT]
        ):
            raise ValueError("recipient or donor does not reproduce the reference")
        if method == same and {k: v for k, v in z.items() if k != "exchange"} != parent:
            raise ValueError("transfer of an identical projection changed the measurement")
        # If all differing contacts moved, the second brain must predict
        # exactly the donor's entire future, including every subsequent update.
        if method == ("both" if recipient in PAIRS[0] else "motor"):
            for key, start in (
                ("trajectory", 1),
                ("training", AT),
                ("boundaries", AT),
                ("weights", 0),
                ("tests", 0),
            ):
                if z[key][start:] != other[key][start:]:
                    raise ValueError("a difference survived the complete exchange")


def summarize(items):
    spec = designs()
    if set(items) != set(spec):
        raise ValueError("missing transfer condition")
    n = items["rule"]["description"]["seed"]
    ref = job(n, 0, spec["rule"])["probes"]
    scores = {}
    for k, item in items.items():
        if "-" in k:
            verify_pair(items, k)
        states = check(n, spec[k], item["records"])
        scores[k] = {str(t): measures(n, [x[t] for x in states], ref) for t in TIMES}
    return scores


def describe(rows):
    groups = defaultdict(dict)
    for row in rows:
        meta = row["description"]
        if meta["name"] in groups[meta["seed"]]:
            raise ValueError("duplicate transfer condition")
        groups[meta["seed"]][meta["name"]] = row
    starts = {str(n): summarize(group) for n, group in groups.items()}
    keys = next(iter(starts.values()))["rule"]["0"]
    means = {
        k: {
            str(t): {z: mean(s[k][str(t)][z].bit_count() for s in starts.values()) for z in keys}
            for t in TIMES
        }
        for k in designs()
    }
    return {"starts": starts, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
