"""Reciprocal state transfer at the end of the silent interval of the visual model."""

from collections import Counter
from pathlib import Path

from sensory_organization.trials import digest

from . import visual_placement as base
from . import visual_release as release
from .cohort import records, run

REVISION = "7725e9375b8d4bb123dbb61434a304af5593244a"
SEEDS = base.SEEDS
POOLS = Path(__file__).parent / "results/visual-release.jsonl.xz"
ROUTES = (("frozen", "reset"), ("reset", "frozen"))
STATES = ("observed", "fresh")
FIELDS = ("core", "motor", "keys")
COORDINATES = {
    "aligned": (),
    "voltage": (0,),
    "burst": (1,),
    "adaptation": (2,),
    "threshold": (4,),
    "intrinsic": (1, 2, 3, 4),
    "core": (0, 1, 2, 3, 4),
    "motor": (),
    "all": (0, 1, 2, 3, 4),
}


def designs():
    return {k: v | {"transfer_cells": True} for k, v in release.designs().items()}


def split(response):
    z = response.copy()
    cells = z.pop("cells")
    original, panels = release.split(z)
    return cells, original, panels


def check(seed, spec, record):
    if (
        record["request"] != digest(base.request(seed, spec))
        or set(record["cells"]) != set(STATES)
        or not spec["transfer_cells"]
        or not spec["reset_release"]
    ):
        raise ValueError("unmatched cell experiment")
    for group in record["cells"].values():
        if set(group) != {"frozen", "reset"}:
            raise ValueError("missing direction")
        for recipient, donor in ROUTES:
            target = group[recipient]
            if set(target) != set(COORDINATES):
                raise ValueError("missing treatment")
            for part, plan in target.items():
                if len(plan["trials"]) != 49 or len(plan["states"]) != 361:
                    raise ValueError("missing trial or cell")
                left = target["aligned"]["states"]
                right = group[donor]["aligned"]["states"]
                for i, (ident, values) in enumerate(plan["states"]):
                    copy = (
                        COORDINATES[part] if i < 256 else (0,) if part in ("motor", "all") else ()
                    )
                    if (
                        ident != i + 768
                        or len(values) != 5
                        or any(
                            v != (right if j in copy else left)[i][1][j]
                            for j, v in enumerate(values)
                        )
                    ):
                        raise ValueError("incorrect cell state")


def capture(binary, seed, spec):
    full = base.capture(binary, seed, spec)
    cells, original, panels = split(full["response"])
    row = {
        "request": full["request"],
        "parent": digest(original),
        "pools": digest(panels),
        "cells": cells,
    }
    check(seed, spec, row)
    return row


def score(reference, donor, measured):
    counts = Counter()
    for i, (l, r, y) in enumerate(zip(reference, donor, measured, strict=True)):
        if len({(p["start"], p["end"], p["input"]) for p in (l, r, y)}) != 1:
            raise ValueError("different sensory panel")
        if i == 48:
            if any(y[k] for k in FIELDS):
                raise ValueError("response to black frame")
            continue
        joint = []
        for k in FIELDS:
            a, b, c = (sorted(p[k]) for p in (l, r, y))
            joint.append((a, b, c))
            counts[k + "_eligible"] += a != b
            counts[k + "_donor"] += a != b and c == b
            counts[k + "_recipient"] += a != b and c == a
            counts[k + "_other"] += a != b and c != a and c != b
            counts[k + "_new"] += a == b and c != a
        counts["donor_mismatch"] += any(b != c for a, b, c in joint)
        counts["recipient_mismatch"] += any(a != c for a, b, c in joint)
    return counts


def outcomes(cells, original, panels):
    out = {}
    for pool in STATES:
        pair = cells[pool]
        for recipient, donor in ROUTES:
            reference = pair[recipient]["aligned"]
            other = pair[donor]["aligned"]
            history, plan = release.ROUTES[recipient]
            parent = original[history]["plans"][plan] if pool == "observed" else panels[recipient]
            prefix = f"{pool}_{recipient}_"
            out[prefix + "aligned"] = base.compare(parent["trials"], reference["trials"])
            for part, record in pair[recipient].items():
                if part != "aligned":
                    stats = score(reference["trials"], other["trials"], record["trials"])
                    stats["cells"] = sum(
                        a != b for a, b in zip(reference["states"], record["states"], strict=True)
                    )
                    out[prefix + part] = stats
            if (
                pair[recipient]["aligned"]["states"]
                != cells["observed"][recipient]["aligned"]["states"]
            ):
                raise ValueError("release intervention also changed cells")
    return out


def decision(starts):
    decisions = {}
    for recipient, _ in ROUTES:
        prefix = "fresh_" + recipient + "_"
        arms = [item["hippocampal"] for item in starts.values()]
        available = sum(v[prefix + "intrinsic"]["core_eligible"] for v in arms)
        margins = [
            v[prefix + "intrinsic"]["core_donor"] - v[prefix + "voltage"]["core_donor"]
            for v in arms
        ]
        wins = sum(g > 0 for g in margins)
        decisions[recipient] = {
            "eligible": available,
            "margin": sum(margins),
            "wins": wins,
            "passed": available > 0 and 10 * sum(margins) >= available and wins >= 12,
        }
    full = sum(
        group[f"fresh_{recipient}_all"]["donor_mismatch"]
        for row in starts.values()
        for group in row.values()
        for recipient, _ in ROUTES
    )
    empty = sum(
        row["cortical"][f"{pool}_{recipient}_intrinsic"]["recipient_mismatch"]
        for row in starts.values()
        for pool in STATES
        for recipient, _ in ROUTES
    )
    decisions["complete"] = {"differences": full, "passed": full == 0}
    decisions["control"] = {"differences": empty, "passed": empty == 0}
    return decisions


def report(rows):
    starts = {}
    totals = {}
    for item, raw, extra in zip(rows, records(release.ARCHIVE), records(POOLS), strict=True):
        info = item["description"]
        n, k = str(info["seed"]), info["name"]
        data = item["records"]
        original = raw["records"]["response"]
        panels = extra["records"]["panels"]
        if (
            data["parent"] != digest(original)
            or data["parent"] != extra["records"]["parent"]
            or data["pools"] != digest(panels)
            or str(original["seed"]) != n
            or original["architecture"] != base.PROFILE[k]
            or k in starts.get(n, {})
        ):
            raise ValueError("different original or release observations")
        result = outcomes(data["cells"], original, panels)
        starts.setdefault(n, {})[k] = result
        for field, values in result.items():
            totals.setdefault(k, {}).setdefault(field, Counter()).update(values)
    if list(starts) != list(map(str, SEEDS)) or any(
        set(g) != set(base.PROFILE) for g in starts.values()
    ):
        raise ValueError("unexpected sample")
    return {"starts": starts, "means": totals, "decisions": decision(starts)}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
