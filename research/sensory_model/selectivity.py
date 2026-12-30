"""Separate learned movements from activity elicited by new signs on an identical test panel."""

import random
from collections import defaultdict
from functools import cache
from itertools import combinations, permutations, product
from statistics import mean

from sensory_organization.forecast_search import run
from sensory_organization.temporal import choose, inspect, mask, readout, simulate
from sensory_organization.trials import NOVEL, TRAIN, bank, digest, targets

from .retention import verify_limits
from .reversal import practice

SEEDS = list(range(30810, 30814))
REVISION = "869997f9eeafddf4bad818996c2de1d24d7a542f"
SIGNS = "imcxhry"
BITS = (0, 1)


def mode(low=None, high=None, code=None, ongoing=False, program="SS", rotation=None):
    spec = practice(program)
    cfg = spec["config"]
    if low is not None:
        cfg.update(low=low, high=high)
    if code is not None:
        if ongoing:
            cfg["maintenance"]["caps"]["code"] = code
        else:
            spec["retrieval"] = {"code": code}
    return spec | {"rotation": rotation}


def designs():
    return {
        "original": mode(),
        "threshold": mode(0.165, 0.34),
        "strict": mode(0.225, 0.37),
        "lower": mode(0.042, 0.09),
        "output": mode(0.042, 0.09, 0.05),
        "during": mode(0.042, 0.09, 0.05, True),
        "original_limit": mode(code=0.05),
        "loose": mode(0.042, 0.09, 0.06),
        "tight": mode(0.042, 0.09, 0.045),
        "long": mode(0.042, 0.09, 0.05, program="SSSSSS"),
        "return": mode(0.042, 0.09, 0.05, program="SSNNNNSSSS"),
        "continuous": mode(0.063, 0.115, 0.08, True),
    }


def letters(seed, spec):
    if spec["rotation"] is None:
        return SIGNS[:4]
    sets = list(combinations(SIGNS, 4))
    return "".join(sets[(seed - spec["rotation"]) % len(sets)])


@cache
def panel():
    return tuple(product(NOVEL, permutations(SIGNS + "-", 2), BITS))


def request(seed, world, spec, *, eye=None):
    if eye is None:
        eye = bank("still")
    taught = letters(seed, spec)
    ports = targets(seed, 0)
    rng = random.Random(f"selection/{seed}")

    def stimulus(v, pair, q):
        return {
            "cue": eye[v, "wg"[q]],
            "frames": [
                {"at": 2400 + 1200 * k, "cue": eye[v, c]} for k, c in enumerate(pair) if c != "-"
            ],
        }

    lessons = []
    for rule in spec["program"]:
        if rule not in "SNM":
            raise ValueError("unrecognized association")
        block = []
        for v, j, slot, q in product(TRAIN, range(4), BITS, BITS):
            pair = ("-" + taught[j]) if slot else (taught[j] + "-")
            shown = slot == (q ^ world ^ (rule == "N"))
            action = ports[j ^ (rule == "M")] if shown else None
            block.append(stimulus(v, pair, q) | {"effect": action, "frozen": False})
        rng.shuffle(block)
        lessons.extend(block)
    job = {
        "seed": seed,
        "timed_visual": spec["config"],
        "lessons": lessons,
        "probes": [stimulus(*p) for p in panel()] + [{"cue": ()}],
    }
    if spec["retrieval"] is not None:
        job["retrieval"] = spec["retrieval"]
    return job


def check(seed, spec, records, *, eye=None):
    outputs = []
    prev = None
    for w, r in zip(BITS, records, strict=True):
        job = request(seed, w, spec, eye=eye)
        if digest(job) != r["request"]:
            raise ValueError("changed visual exercises")
        verify_limits(job, r["response"])
        outputs.append(inspect(job, r["response"]))
        visible = (job["probes"], [(m["cue"], m["frames"]) for m in job["lessons"]])
        if prev is not None and visible != prev:
            raise ValueError("differing visual inputs")
        prev = visible
    return outputs


def capture(binary, seed, spec):
    records = [simulate(binary, request(seed, w, spec)) for w in BITS]
    check(seed, spec, records)
    return records


def measure(seed, spec, outputs, *, eye=None):
    rule = spec["program"][-1]
    taught = letters(seed, spec)
    ports = dict(zip(taught, targets(seed, 3 if rule == "M" else 0), strict=True))
    if eye is None:
        eye = bank("still")
    rates = defaultdict(list)
    known = defaultdict(list)
    grouped = defaultdict(list)
    for (v, pair, q), a, b in zip(panel(), *(s[:-1] for s in outputs), strict=True):
        for w, cells in enumerate((a, b)):
            slot = q ^ w ^ (rule == "N")
            key = pair[slot]
            other = pair[1 - slot]
            kind = "empty" if key == "-" else ("familiar" if key in taught else "novel")
            action = choose(cells)
            hit = action == ports.get(key, -2)
            inside = readout(cells, spec["config"]) == mask(eye[v, key])
            rates[kind].append(hit)
            rates[kind + "_exact"].append(inside)
            if kind != "empty":
                rates[kind + "_tie"].append(action == -1)
                rates[kind + "_active"].append(action >= 0)
                grouped[v, key].append(hit)
                if other != "-" and (key in taught) != (other in taught):
                    rates[kind + "_mixed"].append(hit)
            if all(k in taught + "-" for k in pair):
                known[v, frozenset(pair) - {"-"}].append(hit)
    for v, (i, j) in product(NOVEL, combinations(taught, 2)):
        trials = known[v, frozenset((i, j))] + known[v, frozenset(i)] + known[v, frozenset(j)]
        if len(trials) != 24:
            raise ValueError("unbalanced role or omission")
        rates["full"].append(all(trials))
    complete = {}
    for (v, k), items in grouped.items():
        if len(items) != 28:
            raise ValueError("incomplete sign history")
        complete[v + "-" + k] = sum(items)
    rates = {k: mean(a) for k, a in rates.items()}
    rates["balanced"] = (rates["familiar"] + rates["novel"]) / 2
    return rates, complete


def describe(rows):
    starts = {}
    groups = {}
    for row in rows:
        meta = row["description"]
        n, k, spec = meta["seed"], meta["name"], meta["spec"]
        value, g = measure(n, spec, check(n, spec, row["records"]))
        starts.setdefault(str(n), {})[k] = value
        groups.setdefault(str(n), {})[k] = g
    means = {
        k: {m: mean(s[k][m] for s in starts.values()) for m in fields}
        for k, fields in next(iter(starts.values())).items()
    }
    return {"starts": starts, "means": means, "by_sign": groups}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
