"""Replay settled copies without using any reported answers or intermediate thresholds."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from sensory_organization.audit_temporal import input_bits, observed
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_glyph_roles import banks
from .audit_question_confirmation import checks
from .audit_question_layout import ROOT
from .audit_question_memory import reference
from .cohort import batches, records

SEEDS = range(31300, 31303)
ORDERS = ("original", "flip")
GRID = {
    "source": list(product(range(-4, 5, 2), repeat=2)),
    "threshold": list(product(range(0, 10, 3), range(0, 13, 3))),
    "target": list(product([0, 40, 50, 60, 70], [0, 55, 65, 75, 85])),
}


def shifts(points):
    return {f"g{a}p{b}": {"gate": a / 100, "prediction": b / 100} for a, b in points}


def counts(a, b, t, metric, j):
    def ok(block, time="96", phase="first"):
        return bool(block[time][phase][metric] & (1 << j))

    initial = ok(a) and ok(b)
    eligible = initial and not ok(a, "288") and not ok(b, "288")
    old, other = ok(a, t), ok(b, t)
    new, new_other = ok(a, t, "second"), ok(b, t, "second")
    returned = eligible and old and other
    return {
        "initial": initial,
        "eligible": eligible,
        "old": old,
        "new": new,
        "joint": initial and old and new,
        "simple": initial and old and not ok(a, "288"),
        "lost": initial and ok(a, "288") and not old,
        "returned": returned,
        "retained": initial and old and other,
        "both": returned and new and new_other,
        "joint_histories": initial and old and other and new and new_other,
    }


def summarize(starts, grid):
    totals = {}
    comparisons = {}
    for n, results in starts.items():
        comparisons[n] = {}
        for arm, order in product(grid, ORDERS):
            prefix = arm + "-" + order
            a, b = results[prefix + "-previous"], results[prefix + "-opposite"]
            for t in ("288", *shifts(grid[arm])):
                key = arm + "-" + t
                for metric in ("correct", "transfer", "internal"):
                    for i in range(9 if metric == "transfer" else 18):
                        row = counts(a, b, t, metric, i)
                        groups = [key, key + "-" + order]
                        if metric == "correct":
                            groups.append(key + "-" + ("zoom2", "joint", "bold")[i // 6])
                            comparisons[n].setdefault(key, Counter()).update(row)
                        for k in groups:
                            totals.setdefault(k, {}).setdefault(metric, Counter()).update(row)
    return comparisons, totals


def same_later_training(a, b):
    for x, y in zip(a, b, strict=True):
        for i, (l, r) in enumerate(zip(x["training"], y["training"], strict=True)):
            left, right = observed(l), observed(r)
            teachers = [(u.get(6201, 0) >> 128) % (2**32) for u in (left, right)]
            if input_bits(left) != input_bits(right) or (teachers[0] == teachers[1]) != (i >= 96):
                raise ValueError("unmatched practice histories")


def verify_entry(row, expected, glyphs, totals, grid):
    d = row["description"]
    spec, n = d["spec"], d["seed"]
    arm, order, history = d["name"].split("-")
    reverse = history == "opposite"
    levels = shifts(grid[arm])
    checks()["physical-" + arm](spec | {"program": "SSNNNN"})
    if (
        spec["program"] != ("NNNNNN" if reverse else "SSNNNN")
        or spec["layout"] != "legacy"
        or spec["flip"] != (order == "flip")
        or spec["threshold_probes"] != list(levels.values())
        or any(k in spec["config"] for k in ("slow", "clock", "dual"))
    ):
        raise ValueError("changed history or threshold assignments")
    outputs = [v["response"] for v in row["records"]]
    if len(outputs) != 2 or any(
        r["seed"] != n or not same_config(r["timed_visual"], spec["config"]) for r in outputs
    ):
        raise ValueError("different visual graph")
    book = glyphs
    if order == "flip":
        book = {(v, {"w": "g", "g": "w"}.get(k, k)): z for (v, k), z in glyphs.items()}
    measured = reference(outputs, n, "physical", book, totals, opposite=reverse, shifts=levels)
    if measured["masks"] != expected:
        raise ValueError("different visual responses after threshold adjustment")
    return outputs


def audit(rows, x, raster, *, grid=GRID, seeds=SEEDS):
    glyphs = banks(raster)["adklotv", "legacy"]
    names = {"-".join(k) for k in product(grid, ORDERS, ("previous", "opposite"))}
    if set(x["starts"]) != set(map(str, seeds)):
        raise ValueError("changed sample of starts")
    totals = Counter()
    for expected, (n, block) in zip(seeds, batches(rows), strict=True):
        if n != expected or len(block) != len(names) or set(x["starts"][str(n)]) != names:
            raise ValueError("different conditions or starts")
        runs = {}
        for row in block:
            k = row["description"]["name"]
            runs[k] = verify_entry(row, x["starts"][str(n)][k], glyphs, totals, grid)
        if set(runs) != names:
            raise ValueError("unpaired measurements")
        for arm, order in product(grid, ORDERS):
            key = arm + "-" + order
            same_later_training(runs[key + "-previous"], runs[key + "-opposite"])
    if summarize(x["starts"], grid) != (x["counts"], x["means"]):
        raise ValueError("wrong number of history-specific returns")
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--signals", type=Path, default=ROOT / "glyph-field.jsonl.xz")
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.signals)))
