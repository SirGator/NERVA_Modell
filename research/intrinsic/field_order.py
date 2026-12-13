"""H246. Compare exact ordered and unordered horizontal pairs in archived H237 sensor rasters."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from .duplicate_fields import TOP, END
from .hundred_audit import exact
from .located_trace import fields
from .sequence_origin import archive, raster

STEPS = (1, 2, 4, 8, 16, 32, 64, 128)
SHIFT = 22


def translate(gray):
    """Blank the newly exposed margin. No wrap-around. Only dark pixels define a field."""
    require(not (gray[TOP:END, -SHIFT:] <= 71).any(), "cropped ink")
    out = gray.copy()
    out[TOP:END, SHIFT:] = gray[TOP:END, :-SHIFT]
    out[TOP:END, :SHIFT] = 150
    return out


def dense(grids):
    """Assign one common lossless 32-bit index per 64-bit pattern, including blank."""
    values, inverse = np.unique(np.stack(grids), return_inverse=True)
    require(len(values) <= 2**32, "pair encoding overflow")
    return inverse.reshape((len(grids), *grids[0].shape)).astype(np.uint64)


def pairs(grid, step, ordered):
    require(0 < step < grid.shape[1], "pair distance")
    first, second = grid[:, :-step], grid[:, step:]
    if not ordered:
        first, second = np.minimum(first, second), np.maximum(first, second)
    return (first << 32) | second


def hist(grid):
    keys, values = np.unique(grid, return_counts=True)
    return dict(zip(keys.tolist(), values.tolist(), strict=True))


def diff(old, new):
    signs = {key: new.get(key, 0) - old.get(key, 0)
             for key in old.keys() | new.keys() if old.get(key) != new.get(key)}
    require(sum(signs.values()) == 0, "unequal field budgets")
    return signs, dict(changed=len(signs), l1=sum(map(abs, signs.values())),
                       lost=len(old.keys() - new.keys()), gained=len(new.keys() - old.keys()))


def contrasts(values):
    """Both backgrounds use identical field IDs. Keep within-pair delta signs."""
    records = []
    order, control = [], []
    for group in values:
        single, first, last, moved_first, moved_last = [hist(grid) for grid in group]
        delta, main = diff(first, last)
        shifted, moved = diff(moved_first, moved_last)
        varying, count = diff(single, last)
        order.append(delta)
        control.append(varying)
        records.append(dict(order=main, control=count, translated=moved,
                            same_delta=delta == shifted,
                            location=diff(first, moved_first)[1]))
    return dict(backgrounds=records, same_order=order[0] == order[1],
                same_control=control[0] == control[1])


def histories(rows, left, right):
    """Stop at a different choice. The question begins with slot 9."""
    for i in range(-9, 0):
        a, b = rows[left+i], rows[right+i]
        require(a["sensor"] == b["sensor"] and a["sent"] == b["sent"] and
                a["executed"] == b["executed"] and exact(a["net"], b["net"]), "unmatched history")
    first = dict(signature=None, motor=None, drive=None, action=None)
    count = 0
    for i in range(8):
        a, b = rows[left+i], rows[right+i]
        require(a["executed"] == b["executed"] and a["slot"] == b["slot"] == 9+i, "motor history")
        for j, (x, y) in enumerate(zip(a["net"]["bins"], b["net"]["bins"], strict=True)):
            if x["signature"] != y["signature"] and first["signature"] is None:
                first["signature"] = [9+i, j]
            if (x["relay"], x["inhibition"]) != (y["relay"], y["inhibition"]) and first["drive"] is None:
                first["drive"] = [9+i, j]
        if a["net"]["motor"] != b["net"]["motor"] and first["motor"] is None:
            first["motor"] = 9+i
        count += 1
        if a["sent"] != b["sent"]:
            first["action"] = 9+i
            break
    return dict(first=first, steps=count)


def measure(base):
    root = base/"H237"
    runs, audit, rows = archive(root, "tests")
    require(len(rows) == audit["windows"] == 272 and len(runs) == 16, "H237 coverage")
    evidence, grids = [], []
    for offset in (0, 136):
        indices = [offset+i for i in (9, 77, 111)]
        selected = [rows[i] for i in indices]
        require([x["task"] for x in selected] == [34, 38, 40] and
                all(x["slot"] == 9 and x["i"] == i and x["trial"] == i//17 and not x["executed"]
                    for x, i in zip(selected, indices, strict=True))
                and len({runs[i//17]["before"] for i in indices}) == 1, "question origin")
        gray = [raster(root/"tests", x) for x in selected]
        different = gray[1] != gray[2]
        require(not different[:TOP].any() and not different[END:].any(), "changed background")
        views = [fields(g) for g in gray + [translate(g) for g in gray[1:]]]
        grids.extend(views)
        evidence.append(dict(indices=indices, sensors=[x["sensor"] for x in selected],
                             changed_pixels=int(different.sum()), changed_fields=int((views[1]!=views[2]).sum()),
                             moved_fields=int((views[1]!=views[3]).sum()),
                             order=histories(rows, indices[1], indices[2]),
                             control=histories(rows, indices[0], indices[2])))
    groups = dense(grids).reshape(2, 5, *grids[0].shape)
    del grids
    results = {}
    for step in STEPS:
        results[step] = {}
        for label in ("ordered", "unordered"):
            results[step][label] = contrasts(
                ([pairs(g, step, label == "ordered") for g in group] for group in groups))
        print("checked", step, flush=True)
    return dict(protocol="H246", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H246.md")),
                audit=journal.fingerprint(root/"tests/audit.json"), evidence=evidence,
                single=contrasts(groups), pairs=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    folder = cli.parse_args().archive.resolve()
    data = measure(folder)
    (folder/"H246").mkdir(exist_ok=True)
    dest = folder/"H246/results.json"
    with dest.open("x") as stream:
        print(journal.compact(data), file=stream)
    print("verified", journal.fingerprint(dest))
