"""Independently replay cell coordinates, sensor trains, timing and exact response transfers."""

import json
import math
import subprocess
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import digest, encode, read

from . import audit_visual_placement as base
from . import audit_visual_release as release
from .cohort import records

POOLS = Path(__file__).parent / "results/visual-release.jsonl.xz"
# One bit per value in the native order, low to high.
BITS = {
    "aligned": 0,
    "voltage": 1,
    "burst": 2,
    "adaptation": 4,
    "threshold": 16,
    "intrinsic": 30,
    "core": 31,
    "motor": 0,
    "all": 31,
}
MODES = ("observed", "fresh")
SIDES = ("frozen", "reset")


def coordinates(a, b, y, part):
    count = 0
    for i, own, donor, actual in zip(range(768, 1129), a, b, y, strict=True):
        if (own[0], donor[0], actual[0]) != (i, i, i) or len(actual[1]) != 5:
            raise ValueError("unmatched cell")
        mask = BITS[part] if i < 1024 else int(part in ("all", "motor"))
        for j, (l, r, v) in enumerate(zip(own[1], donor[1], actual[1], strict=True)):
            value = base.decode(v)
            if (
                not math.isfinite(value)
                or j > 0
                and value < 0
                or v != (r if mask & (1 << j) else l)
            ):
                raise ValueError("unmatched transfer")
        count += actual != own
    return count


def classify(a, b, c):
    out = {}
    joint = set()
    own = set()
    for k in ("core", "keys", "motor"):
        relevant = release.masks(a, b, k)
        from_donor = release.masks(c, b, k)
        from_recipient = release.masks(c, a, k)
        out[k + "_eligible"] = len(relevant)
        out[k + "_donor"] = len(relevant - from_donor)
        out[k + "_recipient"] = len(relevant - from_recipient)
        out[k + "_other"] = len(relevant & from_donor & from_recipient)
        out[k + "_new"] = len(from_donor - relevant)
        joint.update(from_donor)
        own.update(from_recipient)
    out["donor_mismatch"] = len(joint)
    out["recipient_mismatch"] = len(own)
    return out


def replay(item, raw, pools, n, name, totals, binary=None):
    info = item["description"]
    task = base.job(n, name) | {"transfer_cells": True, "reset_release": True}
    record = item["records"]
    cells = record["cells"]
    original = raw["records"]["response"]
    panels = pools["records"]["panels"]
    if (
        info["seed"] != n
        or info["name"] != name
        or info["spec"]
        != {k: v for k, v in task.items() if k not in ("seed", "lessons", "pictures")}
        or record["request"] != digest(task)
        or record["parent"] != digest(original)
        or record["pools"] != digest(panels)
        or record["parent"] != pools["records"]["parent"]
        or original["seed"] != n
        or original["architecture"] != name.capitalize()
        or set(cells) != set(MODES)
    ):
        raise ValueError("unmatched cell archive")
    if binary is not None:
        z = json.loads(subprocess.check_output([binary], input=encode(task)))
        if z.pop("cells") != cells:
            raise ValueError("different cell probe")
        for arm, (side, plan) in release.ROUTES.items():
            if z[side]["fresh"][plan] != panels[arm]:
                raise ValueError("different release probe")
        for side in ("learned", "frozen"):
            z[side].pop("fresh")
        if z != original:
            raise ValueError("different initial experiment")
        totals["identical_replays"] += 1
    _, inputs = base.sensor_trains(task)
    result = {}
    for mode in MODES:
        pair = cells[mode]
        if set(pair) != set(SIDES) or any(set(g) != set(BITS) for g in pair.values()):
            raise ValueError("unmatched treatments")
        aligned = {
            k: base.panel(v["aligned"]["trials"], inputs, 100, totals) for k, v in pair.items()
        }
        for own, other in zip(SIDES, reversed(SIDES), strict=True):
            left = pair[own]["aligned"]["states"]
            right = pair[other]["aligned"]["states"]
            if left != cells["observed"][own]["aligned"]["states"]:
                raise ValueError("release intervention also changed cells")
            history, plan = release.ROUTES[own]
            previous = panels[own] if mode == "fresh" else original[history]["plans"][plan]
            ref = base.panel(previous["trials"], inputs, 100, Counter())
            prefix = f"{mode}_{own}_"
            result[prefix + "aligned"] = base.differences(ref, aligned[own])
            for part, v in pair[own].items():
                changed = coordinates(left, right, v["states"], part)
                totals["cell_states"] += 361
                if part == "aligned":
                    continue
                actual = base.panel(v["trials"], inputs, 100, totals)
                counts = classify(aligned[own], aligned[other], actual)
                result[prefix + part] = counts | {"cells": changed}
    totals["networks"] += 1
    return result


def decide(starts):
    out = {}
    for dest in SIDES:
        prefix = f"fresh_{dest}_"
        paired = [g["hippocampal"] for g in starts.values()]
        total = sum(v[prefix + "voltage"]["core_eligible"] for v in paired)
        a = [v[prefix + "intrinsic"]["core_donor"] for v in paired]
        b = [v[prefix + "voltage"]["core_donor"] for v in paired]
        margin = sum(a) - sum(b)
        wins = len([1 for x, y in zip(a, b, strict=True) if x > y])
        out[dest] = {
            "eligible": total,
            "margin": margin,
            "wins": wins,
            "passed": total > 0 and wins >= 12 and margin >= math.ceil(total / 10),
        }
    wrong = control = 0
    for item in starts.values():
        for dest in SIDES:
            for profile in base.NAMES:
                wrong += item[profile]["fresh_" + dest + "_all"]["donor_mismatch"]
            for mode in MODES:
                control += item["cortical"][mode + "_" + dest + "_intrinsic"]["recipient_mismatch"]
    out["complete"] = {"differences": wrong, "passed": not wrong}
    out["control"] = {"differences": control, "passed": not control}
    return out


def audit(rows, x, binary=None):
    totals = Counter()
    means = {}
    starts = {}
    expected = ((n, k) for n in base.SEEDS for k in base.NAMES)
    for (n, k), row, old, pools in zip(
        expected, rows, records(release.PARENT), records(POOLS), strict=True
    ):
        values = replay(row, old, pools, n, k, totals, binary)
        starts.setdefault(str(n), {})[k] = values
        for arm, v in values.items():
            means.setdefault(k, {}).setdefault(arm, Counter()).update(v)
    if (
        totals["blank_active"]
        or x["starts"] != starts
        or x["means"] != means
        or x["decisions"] != decide(starts)
    ):
        raise ValueError("different exact transfers or decisions")
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--binary", type=Path, help="Also rerun the model and compare every observation")
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates), args.binary))
