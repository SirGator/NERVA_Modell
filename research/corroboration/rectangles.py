"""Audit disjoint four-corner certificates on measured currents after instruction."""

from fractions import Fraction
from itertools import combinations
from pathlib import Path
import argparse
import numpy as np

from capability_lab.choice import selection
from capability_lab.experiment import read, check, save
from .pressure import SEEDS, CAPACITY, curriculum
from .evaluate import write

T = Fraction.from_float(float(np.float32(1e-5)))


def rectangles(bits):
    used = set()
    for r, s in combinations(range(16), 2):
        for u, v in combinations(range(16), 2):
            cell = (16 * r + u, 16 * r + v, 16 * s + u, 16 * s + v)
            if any(k not in bits or k in used for k in cell):
                continue
            marks = tuple(bits[k] for k in cell)
            if marks not in ((1, 0, 0, 1), (0, 1, 1, 0)):
                continue
            used.update(cell)
            yield cell if marks[0] else (cell[1], cell[0], cell[3], cell[2])


def audit(bits, groups, rec):
    state = rec["states"][1]
    motor = selection(rec["motor"][1])
    records = []
    margin = {}
    touched = set()
    for k in bits:
        a, b, c, d = state["volts"][k][:4]
        margin[k] = Fraction(b) - Fraction(a)
        if any(j >= 48 for j in state["active"][k]):
            touched.add(k)
        else:
            check(c == d == 0, "upper potential without recruitment")
            # The signed difference of the stored f32 currents must clear
            # the threshold in exact arithmetic on every successful probe.
            if motor[k] == bits[k]:
                check((2 * bits[k] - 1) * margin[k] >= T, "insufficient margin")
    for group in groups:
        a, b, c, d = (margin[k] for k in group)
        hit = sum(int(motor[k] == bits[k]) for k in group)
        residue = a - b - c + d
        check(abs(residue) < 4 * T, "residual too large")
        extra = bool(touched.intersection(group))
        check(hit <= 3 + int(extra), "Lean bound violated")
        records.append((extra, hit, float(abs(residue))))
    lower = sum(not r[0] for r in records)
    actual = sum(int(motor[k] != bits[k]) for k in bits)
    within = sum(4 - r[1] for r in records)
    check(lower <= within <= actual, "undercount")
    return dict(
        bound=lower,
        within=within,
        actual=actual,
        complete=sum(r[1] == 4 for r in records),
        max_residual=max((r[2] for r in records), default=0.0),
    )


def run(root, out):
    all_rows = []
    for seed in SEEDS:
        trial = read(root / "pressure" / f"{seed}.json.gz")
        order, lessons = curriculum(seed)
        check(trial["order"] == order and trial["lessons"] == lessons, "different material")
        bits = {k: v for k, (_, v) in zip(order, lessons, strict=True)}
        groups = list(rectangles(bits))
        check(len({k for g in groups for k in g}) == 4 * len(groups), "overlap")
        variants = {}
        for name in CAPACITY:
            a, b = [side[name] for side in trial["sides"]]
            for k in bits:
                check(
                    a["motor"][1][k] == b["motor"][1][k]
                    and a["states"][1]["volts"][k] == b["states"][1]["volts"][k]
                    and a["states"][1]["active"][k] == b["states"][1]["active"][k],
                    "cannot pool worlds",
                )
            variants[name] = audit(bits, groups, a)
        all_rows.append(dict(seed=seed, groups=groups, variants=variants))
    totals = {}
    for name in CAPACITY:
        values = [a["variants"][name] for a in all_rows]
        totals[name] = {
            k: sum(r[k] for r in values) for k in ("within", "bound", "actual", "complete")
        }
        totals[name]["max_residual"] = max(r["max_residual"] for r in values)
    save(out / "groups.json.gz", all_rows)
    report = dict(
        groups=sum(len(t["groups"]) for t in all_rows),
        threshold=float(T),
        new=128 * len(SEEDS),
        totals=totals,
    )
    write(out / "rectangles.json", report)
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    run(**vars(p.parse_args()))
