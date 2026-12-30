"""Spatial cost of disinhibiting the support layer from a learned motion prediction."""

from collections import Counter
from functools import cache
from itertools import product

from sensory_organization.foreground import compress
from sensory_organization.temporal import same_config
from sensory_organization.trials import digest

from .cohort import batches, run
from .field_transfer import SEEDS, cursor, extra
from .glyph_inputs import ALL, CHECKSUM, VIEWS, inputs
from .model import compute, field
from .spatial import measure, signed

REVISION = "8c140f0dbe58e8e3c87d6c928dc35b15675f78ca"
MOVEMENT = -1279
SHIFTS = {"margin": -4, "outside": -36}
SIZES = {"sixteen": 16, "seventeen": 17, "twentyfour": 24, "twentysix": 26}
MODES = ("still", "move", "far", "near", "edge", "nine", *SIZES, *SHIFTS)


def designs():
    return {
        name: {"veto": strength, "focus": control, "images": CHECKSUM}
        for name, control, strength in [
            ("off", "disconnected", 0.015),
            ("global", "global", 0.015),
            ("same", "same", 0.015),
            ("matched", "opposite", 0.015),
            ("strict", "opposite", 0.03),
            ("weak", "opposite", 0.01),
            ("loose", "opposite", 0.005),
        ]
    }


def noise(kind):
    if kind in SHIFTS:
        return []
    if kind in SIZES:
        return [[20496 + i % 5 + (i // 5) * 1280, [255] * 3] for i in range(SIZES[kind])]
    return extra(kind)


def scene(view, letter, kind):
    if kind == "still":
        return inputs()[view][letter]
    values = {p + MOVEMENT: c[0] for p, c in cursor(view, "")}
    for p, rgb in inputs()[view][letter]:
        q = p + MOVEMENT + SHIFTS.get(kind, 0)
        values[q] = values.get(q, 0) + rgb[0]
    for q, rgb in noise(kind):
        if q in values:
            raise ValueError("occupied distractor site")
        values[q] = rgb[0]
    if any(abs(v) > 255 for v in values.values()):
        raise ValueError("excess contrast")
    return [[q, [v] * 3] for q, v in sorted(values.items()) if v]


@cache
def scenes(view):
    tests = [scene(view, k, mode) for mode, k in product(MODES, ALL)]
    return tests + [[], tests[0]]


def trial(n, spec):
    view = VIEWS[n]
    task = field([cursor(view, "")], scenes(view), retina="supported")
    task["settings"]["support"]["focus"] = spec["focus"]
    task["settings"]["alignment"]["veto"] = spec["veto"]
    return task


def check(n, spec, records):
    job = trial(n, spec)
    (row,) = records
    r = row["response"]
    if (
        spec["images"] != CHECKSUM
        or row["request"] != digest(job)
        or not same_config(r["settings"], job["settings"])
    ):
        raise ValueError("changed images or control")
    tests = r["tests"]
    if (
        len(r["exposure"]) != 1
        or len(tests) != len(job["tests"])
        or any(tests[-2].values())
        or tests[0] != tests[-1]
    ):
        raise ValueError("incomplete or unstable panel")
    for t in tests:
        if (
            t["changes"]
            or t["cue"] != measure(t["supported"], "paired")
            or not set(t["supported"]) <= set(t["signal"])
        ):
            raise ValueError("invalid suppression or test learning")
    return r


def capture(binary, seed, spec):
    job = trial(seed, spec)
    rows = [{"request": digest(job), "response": compress(compute(binary, "--foreground", job))}]
    check(seed, spec, rows)
    return rows


def metrics(view, r):
    totals = {k: {} for k in ALL}
    for (mode, k), t in zip(product(MODES, ALL), r["tests"][:-2], strict=True):
        base = signed(inputs()[view][k])
        delta = 0 if mode == "still" else MOVEMENT + SHIFTS.get(mode, 0)
        target = {p + delta for p in base}
        actual = set(t["supported"])
        totals[k][mode] = {
            "aligned": set(t["signal"]) == target.union(signed(noise(mode))),
            "field": target == actual,
            "exact": measure(base, "paired") == t["cue"],
            "lost": len(target - actual),
            "added": len(actual - target),
            "silent": not t["cue"],
        }
    return totals


def report(rows):
    results = {}
    totals = {name: {k: Counter() for k in MODES} for name in designs()}
    for v, (i, block) in zip(VIEWS, batches(rows), strict=True):
        view = {}
        raw = {}
        common = set()
        for row in block:
            meta = row["description"]
            name, spec = meta["name"], meta["spec"]
            r = check(i, spec, row["records"])
            common.add(
                digest([r[k] for k in ("pixels", "cells", "contacts", "weights", "centers")])
            )
            code = digest([t["signal"] for t in r["tests"]])
            if raw.setdefault(spec["veto"], code) != code:
                raise ValueError("unchanged matching must give identical residuals")
            view[name] = metrics(v, r)
            for letter in view[name].values():
                for mode, score in letter.items():
                    totals[name][mode].update(score)
        if VIEWS[i] != v or len(common) != 1 or set(view) != set(totals):
            raise ValueError("unequal topology or missing conditions")
        results[v] = view
    return {"views": results, "means": totals}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
