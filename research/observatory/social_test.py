"""Audit isolated, repeated transfer tests without opening a guest or model.

Pass aim then dim for free, static, interactive and mixed training, in order.
All indices are one-based. Image mismatches are reported alongside all scores.
The absence of a local dialogue log and the manifest are protocol evidence,
not an independent observation of a disconnected serial port.
"""
import argparse
import gzip
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from . import audit_task, delay_pixels, journal, rate_audit, rate_transfer

ARMS = ("free", "static", "interactive", "mixed")
WORDS = ("aim", "dim")
TASKS = tuple(f"Type just the first letter of {word}" for word in WORDS)
GLYPH = (8 + 9 * (len(TASKS[0])-3), 86, 9, 18)
LOOK = rate_transfer.LOOK
WIDTH = delay_pixels.WINDOW_US
FIELDS = ("pressed_at_8", "correct_at_8", "single_correct", "single_correct_at_8",
          "single_correct_late", "presses", "candidates", "withheld")


def source(paths, arm):
    metas = [journal.validated(p) for p in paths]
    parents = {Path(m["parent"]).resolve() for m in metas if m.get("parent")}
    if len(parents) != 1 or not all(m.get("parent") for m in metas):
        raise ValueError(f"{arm} requires one shared parent")
    parent, = parents
    training = journal.validated(parent)
    native = training["native"]
    rows = list(journal.entries(parent))
    if (training.get("social", {}).get("arm") != arm or not rows
            or len(rows) != training["observations"] or rows[-1]["end"] != native["offset"]*WIDTH
            or native["last_sent"] != rows[-1]["sent"] or native["last_sent"] not in ([], ["a"], ["d"])
            or journal.fingerprint(parent/"model.nvm") != native["sha256"]):
        raise ValueError(f"{arm} source checkpoint, arm or pending copy differs")
    for folder, m in zip(paths, metas, strict=True):
        if (m.get("isolated_test") is not True or m.get("new_environment") is not True
                or "social" in m or m.get("protocol") == "social"
                or "dialog" in m.get("guest_devices", [])
                or any(folder.glob("partner*.jsonl")) or any(folder.glob("dialogue*.jsonl"))):
            raise ValueError(f"{folder.name} lacks an isolated test record")
        if any(m[k] != training[k] for k in ("config", "iso", "binary")):
            raise ValueError(f"{folder.name} differs from its training configuration")
    return training, metas


def branch(folder, meta, training, task):
    doc = meta["document"]
    if (meta["steps"] != 24 or meta.get("act_every") != LOOK or meta["delay"] != .8
            or meta["mode"] != "tap" or doc["name"] != "Aufgabe.txt"
            or doc["preopened"] is not True or doc["fixed_clock"] is not True):
        raise ValueError(f"{folder.name} test settings differ")
    # Checks the setup keystrokes, parent metadata hash, pending action, all
    # subsequent copies and the actual press/release events after handover.
    stats = audit_task.audit(folder)
    if stats["task"] != task or stats["twin_matches"] != 24:
        raise ValueError(f"{folder.name} task or observer twin differs")
    with gzip.open(folder/"header.json.gz") as stream:
        header = json.load(stream)
    if header["keys"] != ["a", "d"] or header["window_us"] != WIDTH:
        raise ValueError("unexpected physical channels or observation interval")
    rows = list(journal.entries(folder))
    for i, row in enumerate(rows):
        end = (training["native"]["offset"]+i+1)*WIDTH
        if (row["start"] != end-WIDTH+1 or row["end"] != end or row["t"] > row["decided"]
                or i and row["t"] < rows[i-1]["decided"]):
            raise ValueError(f"{folder.name} observation time differs at {i+1}")
    return rows


def contrast(paths, histories):
    # Check each branch's own file even if another branch has the same hash.
    images = {}
    for folder, rows in zip(paths, histories, strict=True):
        for key in {r["image"] for r in rows[:LOOK]}:
            pixels = np.asarray(rate_audit.frame(folder, key))
            if pixels.shape != (800, 1280, 3):
                raise ValueError("expected the full 1280 by 800 desktop")
            images[key] = pixels
    stats = [delay_pixels.differences(images[a["image"]], images[b["image"]], GLYPH)
             for a, b in zip(histories[0][:LOOK], histories[1][:LOOK], strict=True)]
    missing = [i for i, s in enumerate(stats, 1) if not s["inside_roi"]]
    outside = [i for i, s in enumerate(stats, 1) if s["outside_roi"]]
    return dict(all_glyph_only=not (missing or outside), missing_contrast=missing,
                non_glyph_windows=outside, changed_pixels=[s["changed"] for s in stats],
                outside_pixels=[s["outside_roi"] for s in stats])


def audit(folders):
    folders = [Path(p).resolve() for p in folders]
    if len(folders) != 8 or len(set(folders)) != 8:
        raise ValueError("eight distinct isolated tests required")
    arms, histories = {}, {}
    shared = None
    for i, arm in enumerate(ARMS):
        paths = folders[2*i:2*i+2]
        training, metas = source(paths, arm)
        identity = {k: training[k] for k in ("config", "iso", "binary")}
        if shared is None:
            shared = identity
        if shared != identity or training["config"]["keyboard"] != "ad":
            raise ValueError("training configurations differ")
        pair = [branch(p, m, training, task)
                for p, m, task in zip(paths, metas, TASKS, strict=True)]
        histories[arm] = dict(zip(WORDS, pair, strict=True))
        native = training["native"]
        arms[arm] = dict(parent_checkpoint=native["sha256"], pending=native["last_sent"],
                         journals=[m["journal_sha256"] for m in metas], pixels=contrast(paths, pair))

    # Compare complete verified RGB frame IDs before scoring. A mismatch in
    # one pairing cannot remove any episode from the primary denominators.
    mismatches = {}
    for a, b in combinations(ARMS, 2):
        mismatches[f"{b[0].upper()}-{a[0].upper()}"] = {
            w: [i for i, (x, y) in enumerate(zip(histories[a][w][:LOOK],
                                                  histories[b][w][:LOOK], strict=True), 1)
                if x["image"] != y["image"]] for w in WORDS}
    for arm, result in arms.items():
        scores = {w: rate_transfer.score(rows, w[0]) for w, rows in histories[arm].items()}
        result.update(scores=scores, totals={f: sum(s[f] for s in scores.values()) for f in FIELDS})
    deltas = {key: {f: arms[b]["totals"][f]-arms[a]["totals"][f] for f in FIELDS}
              for key, a, b in zip(("S-F", "I-S", "M-I"), ARMS[:-1], ARMS[1:], strict=True)}
    return dict(tasks=TASKS, shared=shared, glyph_xywh=GLYPH, arms=arms, comparisons=deltas,
                same_task_mismatches=mismatches,
                identical_prefixes=not any(indices for pair in mismatches.values() for indices in pair.values()),
                all_glyph_only=all(a["pixels"]["all_glyph_only"] for a in arms.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs=8)
    print(json.dumps(audit(parser.parse_args().folders), indent=2, allow_nan=False))
