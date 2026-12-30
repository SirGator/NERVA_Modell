"""Shift only the selection and prediction thresholds at recall, without editing any synapse."""

from collections import Counter
from itertools import product

from sensory_organization.temporal import inspect, same_config, simulate

from .cohort import batches, run
from .question_confirmation import designs as baseline
from .question_memory import SEEDS, labels_by_step, request
from .question_memory import check as verify
from .question_recall import HISTORIES, ORDERS

REVISION = "9c426a25a346a96c7bee788584b9991e157e82a7"
GRIDS = {
    "target": ((0, 40, 50, 60, 70), (0, 55, 65, 75, 85)),
    "threshold": ((0, 3, 6, 9), (0, 3, 6, 9, 12)),
    "source": ((-4, -2, 0, 2, 4), (-4, -2, 0, 2, 4)),
}


def shifts(arm):
    return [{"gate": g / 100, "prediction": p / 100} for g, p in product(*GRIDS[arm])]


def designs(grid=None):
    if grid is None:
        grid = {k: shifts(k) for k in GRIDS}
    base = baseline()
    return {
        f"{arm}-{order}-{history}": base["physical-" + arm]
        | {
            "layout": "legacy",
            "flip": order == "flip",
            "program": "NNNNNN" if history == "opposite" else "SSNNNN",
            "threshold_probes": grid[arm],
        }
        for arm, order, history in product(grid, ORDERS, HISTORIES)
    }


def label(shift):
    return "g{}p{}".format(*(round(shift[k] * 100) for k in ("gate", "prediction")))


def check(n, spec, records):
    histories = verify(n, spec, records)
    for w, row in enumerate(records):
        setup = request(n, w, spec)
        r = row["response"]
        for shift, reading in zip(setup["threshold_probes"], r["threshold_probes"], strict=True):
            tag = label(shift)
            if (
                tag in histories[w]
                or not same_config(shift, reading["shift"])
                or len(reading["levels"]) != 64
                or reading["unchanged_contacts"] != r["contacts"]
                or reading["step"] != len(setup["lessons"])
                or (not any(shift.values()) and r["tests"] != reading["tests"])
            ):
                raise ValueError("different intervention or sham result")
            probe = {k: r[k] for k in ("seed", "cells", "contacts", "timed_visual", "weights")}
            histories[w][tag] = inspect(
                setup | {"lessons": []}, probe | {"training": [], "tests": reading["tests"]}
            )
    return histories


def capture(binary, seed, spec):
    rows = [simulate(binary, request(seed, w, spec)) for w in (0, 1)]
    check(seed, spec, rows)
    return rows


def metrics(a, b, step, field):
    # Both opposite meanings must be absent in their own control.
    start = a["96"]["first"][field] & b["96"]["first"][field]
    before = a["288"]["first"][field]
    other = b["288"]["first"][field]
    x, y = [d[step]["first"][field] for d in (a, b)]
    u, v = [d[step]["second"][field] for d in (a, b)]
    eligible = start & ~(before | other)
    returns = eligible & x & y
    return {
        "initial": start,
        "eligible": eligible,
        "old": x,
        "new": u,
        "joint": start & x & u,
        "simple": start & x & ~before,
        "lost": start & before & ~x,
        "returned": returns,
        "retained": start & x & y,
        "both": returns & u & v,
        "joint_histories": start & x & y & u & v,
    }


def summary(starts, plans):
    totals = {}
    counts = {}
    for n, block in starts.items():
        counts[n] = {}
        for name, spec in plans.items():
            arm, order, history = name.split("-")
            if history != "previous":
                continue
            a = block[name]
            b = block[arm + "-" + order + "-opposite"]
            for mode in ["288", *map(label, spec["threshold_probes"])]:
                key = arm + "-" + mode
                for field in ("correct", "internal", "transfer"):
                    values = metrics(a, b, mode, field)
                    nums = {k: v.bit_count() for k, v in values.items()}
                    for entry in (key, key + "-" + order):
                        totals.setdefault(entry, {}).setdefault(field, Counter()).update(nums)
                    if field == "correct":
                        counts[n].setdefault(key, Counter()).update(nums)
                        for i, view in enumerate(("zoom2", "joint", "bold")):
                            part = {k: ((v >> (6 * i)) & 63).bit_count() for k, v in values.items()}
                            totals.setdefault(key + "-" + view, {}).setdefault(
                                field, Counter()
                            ).update(part)
    return {"counts": counts, "means": totals}


def report(rows, *, plans=None):
    starts = {}
    for n, block in batches(rows):
        results = {}
        for row in block:
            meta = row["description"]
            spec = meta["spec"]
            histories = check(n, spec, row["records"])
            results[meta["name"]] = labels_by_step(n, spec, histories)
        starts[str(n)] = results
    return {"starts": starts} | summary(starts, designs() if plans is None else plans)


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
