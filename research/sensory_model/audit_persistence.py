"""Independently verify prolonged learning, trace geometry and behavior on each copy."""

import random
from argparse import ArgumentParser
from array import array
from collections import Counter
from math import fsum, isclose, sqrt
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import classroom, input_bits, observed, panel
from sensory_organization.trials import read

from .audit_reacquisition import score
from .budget_replay import verify_series
from .cohort import batches, records

PHASES = (0, 1, 2, 4, 8, 12, 16, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60, 64, 72, 80, 88, 96)
STEPS = [(2 + t) * 48 for t in PHASES] + [4776, 4800, 4848, 4896]
PAIR = {"rule": "opposite", "motor": "alternate"}
ARMS = {"rule": {0: "gate", 2: "prediction"}, "motor": {1: "motor"}}
PROGRAM = {
    "rule": "SS" + "N" * 96 + "SSSS",
    "opposite": "N" * 98 + "SSSS",
    "motor": "SS" + "M" * 96 + "SSSS",
    "alternate": "M" * 98 + "SSSS",
}


def equal(a, b):
    if isinstance(a, dict):
        if not isinstance(b, dict) or a.keys() != b.keys():
            raise ValueError("wrong trace fields")
        for k, v in a.items():
            equal(v, b[k])
    elif isinstance(a, list):
        for x, y in zip(a, b, strict=True):
            equal(x, y)
    elif isinstance(a, float):
        if b is None or not isclose(a, b, rel_tol=1e-11, abs_tol=1e-14):
            raise ValueError(("different trace value", a, b))
    elif a != b:
        raise ValueError(("wrong count", a, b))


def delta(a, b):
    return [x - y for x, y in zip(array("f", a), array("f", b), strict=True)]


def distance(x, y):
    norm = fsum(i * i for i in x)
    left = fsum(j * j for j in y)
    dot = fsum(i * j for i, j in zip(x, y, strict=True))
    return {
        "relative": sqrt(left / norm),
        "cosine": dot / sqrt(norm * left) if left else None,
        "projection": dot / norm,
        "distinct": sum(j != 0 for j in y),
        "maximum": max(map(abs, y)),
    }


def trace(left, right, which):
    if left["timed_visual"] != right["timed_visual"]:
        raise ValueError("configuration mismatch")
    for j, (x, y) in enumerate(zip(left["training"], right["training"], strict=True)):
        a, b = observed(x), observed(y)
        if input_bits(a) != input_bits(b) or (j >= 96 and a.get(6201) != b.get(6201)):
            raise ValueError("unequal experience")
    result = []
    original = {}
    for x, y in zip(left["trajectory"] + [left], right["trajectory"] + [right], strict=True):
        item = {
            "different_trials": sum(
                a["events"] != b["events"] for a, b in zip(x["tests"], y["tests"], strict=True)
            )
        }
        for idx, (u, v) in enumerate(zip(x["weights"], y["weights"], strict=True)):
            if idx in ARMS[which]:
                d = delta(u, v)
                ref = original.setdefault(idx, d)
                item[ARMS[which][idx]] = distance(ref, d)
            elif u != v:
                raise ValueError("unexpected control difference")
        result.append(item)
    return result


def measure(n, block, totals):
    world = {row["description"]["name"]: [r["response"] for r in row["records"]] for row in block}
    if set(world) != set(PROGRAM) or len(block) != len(world):
        raise ValueError("missing matched history")
    ports = list(range(4))
    random.Random(f"ports/{n}").shuffle(ports)
    tasks = list(panel(n, True))
    scores = {}
    for name, pair in world.items():
        if len(pair) != 2:
            raise ValueError("wrong number of meanings")
        classroom(PROGRAM[name], tasks, dict(zip("imcx", ports, strict=True)), pair)
        for z in pair:
            if (
                z["seed"] != n
                or len(z["boundaries"]) != 4896
                or [r["step"] for r in z["trajectory"]] != STEPS[:-1]
            ):
                raise ValueError("wrong measurements")
            totals.update(verify_series(z))
        scores[name] = {}
        for step, *copies in zip(STEPS, *(z["trajectory"] + [z] for z in pair), strict=True):
            scores[name][str(step)] = score(n, tasks, copies)
    profiles = {
        a: [trace(x, y, a) for x, y in zip(world[a], world[b], strict=True)]
        for a, b in PAIR.items()
    }
    return {"traces": profiles, "scores": scores}


def pool(starts):
    out = {}
    for a, b in PAIR.items():
        data = {}
        for i, k in enumerate(STEPS):
            cases = [m[i] for s in starts.values() for m in s["traces"][a]]
            v = {
                "identical_trials": sum(not x["different_trials"] for x in cases),
                "different_trials": sum(x["different_trials"] for x in cases),
                "identical_weights": sum(
                    all(x[p]["maximum"] == 0 for p in ARMS[a].values()) for x in cases
                ),
            }
            for path in ARMS[a].values():
                values = [x[path] for x in cases]
                cos = [x["cosine"] for x in values if x["maximum"]]
                v[path] = {
                    "relative": mean(x["relative"] for x in values),
                    "projection": mean(x["projection"] for x in values),
                    "identical": len(cases) - len(cos),
                    "cosine": mean(cos) if cos else None,
                    "max_contact": max(x["maximum"] for x in values),
                    "distinct": sum(x["distinct"] for x in values),
                }
            v["scores"] = {}
            for arm in (a, b):
                values = [s["scores"][arm][str(k)] for s in starts.values()]
                v["scores"][arm] = {
                    p: sum(bin(x[p])[2:].count("1") for x in values) for p in values[0]
                }
            data[str(k)] = v
        out[a] = data
    return out


def audit(rows, x):
    starts = {}
    totals = Counter()
    for n, block in batches(rows):
        if str(n) in starts:
            raise ValueError("duplicate start")
        starts[str(n)] = measure(n, block, totals)
    if list(starts) != list(map(str, range(31050, 31062))):
        raise ValueError("wrong starts")
    equal({"starts": starts, "means": pool(starts)}, x)
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates)))
