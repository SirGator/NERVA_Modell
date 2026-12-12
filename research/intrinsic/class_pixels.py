"""Read-only, zero-based pixel and response contrasts for H101/H102.

Only recorded model inputs are compared. Guest RGB and the actual filtered
sensor raster are checked separately. Visible replies use fixed GTK geometry.
No OCR, model calls, guest actions or post-session stills enter this audit.
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path

import numpy as np

from observatory import journal, rate_audit, reply_pixels, sensory_audit
from .audit import require
from .class_scale import Fork, TASKS, TRIALS
from .hundred_audit import check_net, lines


@lru_cache(maxsize=12)
def frame(path, key):
    rgb = np.asarray(rate_audit.frame(path, key))
    require(rgb.shape == (800, 1280, 3), "expected a full 1280x800 RGB screen")
    return rgb


@lru_cache(maxsize=128)
def rates(path, key):
    return sensory_audit.features(frame(path, key), 16)["gray"] * np.float32(120)


def difference(left, right):
    """Count pixels, not component channels. Boxes are xyxy with exclusive stops."""
    if left is right or np.array_equal(left, right):
        return dict(pixels=0, box=None, bands=[])
    mask = np.any(left != right, axis=2)
    y, x = np.nonzero(mask)
    edges = np.flatnonzero(np.diff(np.r_[False, mask.any(axis=1), False]))
    bands = []
    for lo, hi in edges.reshape(-1, 2):
        cols = np.flatnonzero(mask[lo:hi].any(axis=0))
        bands.append([int(cols[0]), int(lo), int(cols[-1]+1), int(hi), int(mask[lo:hi].sum())])
    result = dict(pixels=len(x), box=[int(x.min()), int(y.min()), int(x.max()+1), int(y.max()+1)],
                  bands=bands)
    if len(x) <= 500 and all(np.all(a[y, x] == a[y[0], x[0]]) for a in (left, right)):
        result["colors"] = [a[y[0], x[0]].tolist() for a in (left, right)]
    return result


def view(path, row):
    raw = frame(path, row["image"])
    sensor = raw
    if "sensor" in row:
        sensor = frame(path, row["sensor"])
        require(np.array_equal(raw // 5, sensor), "wrong attenuation")
    return raw, sensor


def replies(path, rows, meta):
    presses = [r["i"] for r in rows if r["sent"]]
    log = path / "dialogue.jsonl"
    require(journal.fingerprint(log) == meta["hashes"][log.name], "dialogue journal")
    shown = [e for e in lines(log) if e["type"] == "shown"]
    require(len(shown) == len(presses)//4, "incomplete acknowledgements")
    result = []
    for submitted, ack in zip(presses[3::4], shown):
        visible, status, own, ink = reply_pixels.detect(path, rows, submitted+1, len(rows))
        after = next((r["i"] for r in rows if r["t"] >= ack["t"]), None)
        result.append(dict(submitted=submitted, status=status, ink=ink, first_after_ack=after,
                           own=own-1 if own else None, visible=visible-1 if visible else None))
    return result


def branch(path, fork, protocol):
    meta = json.loads((path / "meta.json").read_text())
    require(meta.get("completed") and meta["protocol"] == protocol and meta["name"] == fork.name and
            meta["steps"] == fork.steps and meta["tick"] == fork.tick and
            meta.get("attenuate", False) == (protocol == "H102"), "condition or completion")
    require(journal.fingerprint(path / "journal.jsonl") == meta["hashes"]["journal.jsonl"], "journal")
    if fork.task:
        parent = path.parent / fork.parent / "meta.json"
        require(meta["parent_hash"] == journal.fingerprint(parent), "changed parent journal")
        # Compare recorded digests without reading multi-GB neural files.
        meta["recorded_state"] = json.loads(parent.read_text())["hashes"]["model.nvm"]
    rows = lines(path / "journal.jsonl")
    require(len(rows) == fork.steps, "incomplete observations")
    prev, ever, echo = None, 0, meta["previous"]
    for i, row in enumerate(rows):
        require((row["i"], row["slot"], row["cells"], row["executed"]) == (i, i, fork.cells, echo)
                and all(row[k] == v for k, v in fork._asdict().items())
                and ("sensor" in row) == (protocol == "H102"), "index, input or copy")
        prev, ever = check_net(row, fork.tick+4*i, prev, ever)
        echo = row["sent"]
    return meta, rows


def pair(root, left, right, protocol):
    paths = [root / f.name for f in (left, right)]
    (a, xs), (b, ys) = [branch(p, f, protocol) for p, f in zip(paths, (left, right))]
    same = all(a[k] == b[k] for k in ("parent_hash", "checkpoint", "previous"))
    if left.task is None or left.teaching == right.teaching:
        require(same, "expected matching parent and pending key")
    require(all(a[k] == b[k] for k in ("binary", "cells", "tick", "seed")), "different runtime")
    first = {}
    detail = []

    def record(field, index, sub=None, values=None):
        if field not in first:
            first[field] = dict(index=index, sub=sub, values=values)

    for i, (x, y) in enumerate(zip(xs, ys, strict=True)):
        (raw_a, sensor_a), (raw_b, sensor_b) = [view(p, r) for p, r in zip(paths, (x, y))]
        original = difference(raw_a, raw_b)
        actual = difference(sensor_a, sensor_b) if protocol == "H102" else original
        channels = []
        if original["pixels"]:
            record("original", i)
        if actual["pixels"]:
            record("sensor", i)
            ra, rb = [rates(p, r.get("sensor", r["image"])) for p, r in zip(paths, (x, y))]
            channels = np.flatnonzero(ra != rb).tolist()
            if channels:
                record("rates", i)
        detail.append(dict(index=i, original=original, sensor=actual, rate_channels=channels))
        for field in ("executed", "sent", "motor"):
            if x[field] != y[field]:
                record("window_motor" if field == "motor" else field, i, values=[x[field], y[field]])
        for j, (u, v) in enumerate(zip(x["net"]["bins"], y["net"]["bins"], strict=True)):
            for field in ("visual", "visual_arrivals", "core", "signature", "traffic", "ever", "integrated",
                          "increase", "decrease", "movement", "motor_arrivals", "motor"):
                if u[field] != v[field]:
                    record(field, i, j, [u[field], v[field]])
    turns = [replies(p, r, m) for p, r, m in zip(paths, (xs, ys), (a, b))] if left.task is None else []
    visible = [t["visible"] for group in turns for t in group if t["visible"] is not None]
    earliest = min(visible, default=None)
    return dict(names=[left.name, right.name], same_parent_and_copy=same,
                same_parent_state_digest=(a["recorded_state"] == b["recorded_state"] if left.task else None),
                choices=["".join((r["sent"] or ["-"])[0] for r in rows) for rows in (xs, ys)],
                replies=turns, first_visible=earliest, first=first, frames=detail,
                sensor_before_visible=(first["sensor"]["index"] < earliest
                                       if earliest is not None and "sensor" in first else None))


def audit(root, blind=False, partial=False):
    protocol = json.loads((root / "meta.json").read_text())["protocol"]
    require(protocol in ("H101", "H102"), "expected H101 or H102")
    report = dict(protocol=protocol, indexing="index and sub start at zero, xyxy boxes exclude end",
                  pairs=[], pending=[])
    for trial in TRIALS:
        a, b = Fork(trial, "correct"), Fork(trial, "demo")
        contrasts = [(a, b)]
        if blind:
            contrasts.extend(tuple(f._replace(task=t) for t in TASKS) for f in (a, b))
            contrasts.extend((a._replace(task=t), b._replace(task=t)) for t in TASKS)
        for left, right in contrasts:
            files = [root / f.name / "meta.json" for f in (left, right)]
            if partial and any(not p.exists() or not json.loads(p.read_text()).get("completed") for p in files):
                report["pending"].append([left.name, right.name])
                continue
            report["pairs"].append(pair(root, left, right, protocol))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--blind", action="store_true", help="include task and parent contrasts")
    parser.add_argument("--partial", action="store_true", help="list missing and unfinished pairs separately")
    args = parser.parse_args()
    print(json.dumps(audit(args.archive, args.blind, args.partial), indent=2))
