"""Evaluate the fixed and shifted paths on whole RGB differences after one exposure."""

import json
import subprocess
from collections import defaultdict
from functools import cache
from itertools import product
from statistics import mean

from .foreground import INDICES, VIEWS, active, compress, raw, run
from .spread import recurrent
from .temporal import same_config
from .trials import bank, digest, encode

REVISION = "c3d69dbbadcd62d0f8b78118e7a2b308bc860636"
LETTERS = "imcxwgry"
LOCAL = tuple(product((-1, 0, 1), repeat=2))
FAR = ((0, -2), (0, 2), (-2, 0), (2, 0))


def config(veto=0.5, reverse=False, center_only=False, strength=0.049, rate=0.3):
    s = recurrent("h", strength, strength, 30)
    s["settings"].update(
        rate=rate, alignment={"veto": veto, "reverse": reverse, "center_only": center_only}
    )
    return s


def designs():
    return {
        "match": config(),
        "fixed": config(0.0, center_only=True),
        "reversed": config(reverse=True),
        "tie": config(0.0),
        "frozen": config(rate=0.0),
        "weak": config(0.1),
        "cut": config(strength=0.0),
    }


def panel():
    for j, k in enumerate(LETTERS):
        for i in range(len(LOCAL)):
            x, y = LOCAL[(i * 5 + j * 2) % 9]
            yield "near" if x or y else "central", k, x, y
            yield "still", k, -x, -y
        for x, y in FAR:
            yield "far", k, x, y
        yield "extra", k, 1, 1
        yield "quiet_extra", k, 0, 0


def shift(changes, x, y):
    if any(not (0 <= p % 1280 + x < 1280 and 0 <= p // 1280 + y < 800) for p, _ in changes):
        raise ValueError("translation leaves the frame")
    return [[p + x + 1280 * y, c] for p, c in changes]


@cache
def stimuli(view):
    tests = []
    for group, k, x, y in panel():
        source = "still" if group in ("still", "quiet_extra") else "stimuli"
        rows = shift(raw(source)[view, k], x, y)
        # One distant negative pixel with the moving cursor, or sixteen
        # with a quiet cursor. The latter also turns on the joint onset.
        if group in ("extra", "quiet_extra"):
            n = 1 if group == "extra" else 16
            rows += [[1280 * 16 + 16 + i, [-255] * 3] for i in range(n)]
        tests.append(rows)
    return tests + [[], tests[0]]


def job(index, spec):
    view = VIEWS[index]
    if spec["letters"] != "h" or spec["history"] != "moving":
        raise ValueError("wrong exposure")
    return {
        "width": 1280,
        "height": 800,
        "exposure": [raw("stimuli")[view, "h"]],
        "tests": stimuli(view),
        "settings": spec["settings"],
    }


def capture(binary, index, spec):
    req = job(index, spec)
    native = subprocess.run(
        [binary, "--foreground"], input=encode(req) + b"\n", check=True, stdout=subprocess.PIPE
    )
    rows = [{"request": digest(req), "response": compress(json.loads(native.stdout))}]
    check(index, spec, rows)
    return rows


def check(index, spec, records):
    req = job(index, spec)
    (row,) = records
    r = row["response"]
    if row["request"] != digest(req) or not same_config(req["settings"], r["settings"]):
        raise ValueError("changed sensory experiment")
    n = len(r["pixels"])
    if (
        r["cells"] != 64 * n + 23
        or len(r["weights"]) != 2 * n
        or r["contacts"] != 126 * n + 6 * r["recurrent_contacts"] + 38
    ):
        raise ValueError("incorrect projection budget")
    if len(r["exposure"]) != 1 or len(r["tests"]) != len(req["tests"]):
        raise ValueError("wrong number of frames")
    if any(r["tests"][-2].values()) or r["tests"][0] != r["tests"][-1]:
        raise ValueError("blank response or order dependence")
    for p in r["tests"]:
        if p["changes"] or active(p).bit_length() > r["cells"]:
            raise ValueError("invalid test spike or ongoing learning")
    return r


def source_index(x, y):
    """Rust orders incoming offsets by row. An observed translation needs its inverse."""
    if (x, y) not in LOCAL:
        raise ValueError("outside the nine projections")
    return 3 * (1 - y) + (1 - x)


def measure(view, r):
    first = 4 + 10 * len(r["pixels"])
    table = defaultdict(list)
    for (group, k, x, y), input_, item in zip(
        panel(), stimuli(view)[:-2], r["tests"][:-2], strict=True
    ):
        expected = {i + 1 for i, c in shift(raw("still")[view, k], x, y) if c[0] >= 48}
        observed = {(i + 1) * (1 if c[0] > 0 else -1) for i, c in input_ if abs(c[0]) >= 48}
        if group == "extra":
            expected.add(-(1280 * 16 + 17))
        if group == "quiet_extra":
            expected = observed
        mask = active(item)
        relay = mask >> (first + 9) & 511
        if relay.bit_count() > 1:
            raise ValueError("conflicting projection reached the output")
        signal = set(item["signal"])
        center = (x, y) in LOCAL
        table[group].append(
            {
                "field": signal == expected,
                "exact": tuple(item["cue"]) == bank("still")[view, k],
                "raw": signal == observed,
                "relay": bool(relay),
                "aligned": center and relay == 1 << source_index(x, y),
                "conflict": bool(mask & (1 << (first + 18))),
            }
        )
    return {
        group: {k: sum(item[k] for item in items) for k in items[0]}
        for group, items in table.items()
    }


def describe(rows):
    results = {}
    refs = {}
    for row in rows:
        meta = row["description"]
        i, name, s = meta["seed"], meta["name"], meta["spec"]
        view = VIEWS[i]
        r = check(i, s, row["records"])
        ref = [r[k] for k in ("pixels", "cells", "contacts", "recurrent_contacts")]
        if refs.setdefault(view, ref) != ref:
            raise ValueError("unequal topology")
        if name not in ("frozen", "cut"):
            trained = (r["weights"], r["exposure"][0]["changes"])
            if refs.setdefault((view, "training"), trained) != trained:
                raise ValueError("test paths changed learning")
        results.setdefault(view, {})[name] = measure(view, r)
    means = {
        a: {
            g: {m: mean(results[v][a][g][m] for v in VIEWS) for m in cols}
            for g, cols in arm.items()
        }
        for a, arm in results[VIEWS[0]].items()
    }
    return {"views": results, "means": means}


if __name__ == "__main__":
    run(INDICES, designs(), describe, REVISION, capture, check)
