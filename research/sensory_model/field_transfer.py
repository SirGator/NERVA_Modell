"""Evaluate motion and noise after transferring the fixed support circuit to new templates."""

from collections import Counter
from functools import cache
from itertools import product

from sensory_organization.foreground import active, compress
from sensory_organization.temporal import same_config
from sensory_organization.trials import digest

from .cohort import batches, run
from .glyph_field import REVISION
from .glyph_inputs import ALL, CHECKSUM, VIEWS, inputs
from .model import compute, field
from .spatial import measure, signed

SEEDS = list(range(len(VIEWS)))
MODES = ("still", "move", "far", "dark", "near", "edge", "nine")


def designs():
    return {
        label: {"retina": profile, "veto": veto, "first": first, "images": CHECKSUM}
        for label, profile, veto, first in [
            ("paired", "paired", 0.1, ""),
            ("weak", "paired", 0.03, ""),
            ("strict", "supported", 0.1, ""),
            ("wide", "supported", 0.03, ""),
            ("printed", "supported", 0.03, "f"),
        ]
    }


@cache
def cursor(view, letter):
    change = {
        381 + x + 1280 * (264 + y): (-255 if x < 16 else 255) for x in range(32) for y in range(20)
    }
    if letter:
        for i, rgb in inputs()[view][letter]:
            if change.get(i) != -255 or len(set(rgb)) != 1:
                raise ValueError("glyph must fit the old cursor")
            change[i] += rgb[0]
    return [[p, [c] * 3] for p, c in sorted(change.items()) if c]


def extra(mode):
    if mode in ("still", "move"):
        return []
    x, y = (379, 269) if mode in ("near", "edge") else (16, 16)
    n = 9 if mode == "nine" else 8
    value = -255 if mode in ("dark", "edge") else 255
    return [[x + i % 3 + 1280 * (y + i // 3), [value] * 3] for i in range(n)]


@cache
def images(view):
    tests = []
    for mode, c in product(MODES, ALL):
        if mode == "still":
            frame = inputs()[view][c]
        else:
            frame = [[p - 1279, rgb] for p, rgb in cursor(view, c)] + extra(mode)
        if len({p for p, rgb in frame}) != len(frame):
            raise ValueError("extra pixel covers a cursor or sign")
        tests.append(frame)
    return tests + [[], tests[0]]


def trial(n, spec):
    view = VIEWS[n]
    job = field([cursor(view, spec["first"])], images(view), retina=spec["retina"])
    job["settings"]["alignment"]["veto"] = spec["veto"]
    return job


def check(n, spec, records):
    job = trial(n, spec)
    (row,) = records
    r = row["response"]
    if (
        spec["images"] != CHECKSUM
        or row["request"] != digest(job)
        or not same_config(r["settings"], job["settings"])
    ):
        raise ValueError("wrong template archive or configuration")
    if len(r["exposure"]) != 1 or len(r["tests"]) != len(job["tests"]):
        raise ValueError("missing trials")
    if (
        r["tests"][0] != r["tests"][-1]
        or any(r["tests"][-2].values())
        or any(x["changes"] for x in r["tests"])
    ):
        raise ValueError("unstable control or training on tests")
    for record in r["exposure"] + r["tests"]:
        signal = record.get("supported", record["signal"])
        if active(record).bit_length() > r["cells"] or measure(signal, "paired") != record["cue"]:
            raise ValueError("incorrect neural readout")
    return r


def capture(binary, n, spec):
    job = trial(n, spec)
    rows = [{"request": digest(job), "response": compress(compute(binary, "--foreground", job))}]
    check(n, spec, rows)
    return rows


def metrics(view, z):
    results = {}
    for (mode, k), trace in zip(product(MODES, ALL), z["tests"][:-2], strict=True):
        base = signed(inputs()[view][k])
        target = {p - (0 if mode == "still" else 1279) for p in base}
        actual = set(trace.get("supported", trace["signal"]))
        pixels = set(trace["signal"])
        electrodes = set(measure(base, "paired"))
        results.setdefault(k, {})[mode] = {
            "aligned": pixels == target.union(signed(extra(mode))),
            "lost": len(target - actual),
            "added": len(actual - target),
            "field": target == actual,
            "exact": sorted(electrodes) == trace["cue"],
            "shared": len(electrodes.intersection(trace["cue"])),
        }
    return results


def report(rows):
    views = {}
    totals = {k: {m: Counter() for m in MODES} for k in designs()}
    joint = {k: Counter() for k in designs()}
    for v, (i, block) in zip(VIEWS, batches(rows), strict=True):
        if VIEWS[i] != v or len(block) != len(totals):
            raise ValueError("wrong scene")
        panel = {}
        residuals = {}
        training = {}
        for row in block:
            meta = row["description"]
            k, spec = meta["name"], meta["spec"]
            z = check(i, spec, row["records"])
            before = digest([z["pixels"], z["weights"]])
            if training.setdefault(spec["first"], before) != before:
                raise ValueError("different initial learning")
            fields = digest([t["signal"] for t in z["tests"]])
            if residuals.setdefault((spec["veto"], spec["first"]), fields) != fields:
                raise ValueError("different upstream residuals")
            panel[k] = metrics(v, z)
            for letter in panel[k].values():
                for m, r in letter.items():
                    totals[k][m].update(r)
                joint[k].update(
                    {s: letter["still"][s] and letter["far"][s] for s in ("exact", "field")}
                )
        if set(panel) != set(totals):
            raise ValueError("missing comparison")
        views[v] = panel
    return {"views": views, "means": totals, "both": joint, "passed": joint["wide"]["exact"] >= 92}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
