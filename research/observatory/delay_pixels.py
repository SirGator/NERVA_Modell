"""Passive full-screen checks for the four continuations specified in DELAY.md.

Use the four completed branches in document order. Only previously recorded
input frames enter the idealized calculations. Rectangles are offline checks
on the comparison, never a crop supplied to the model or the rate encoder.
"""
import argparse
import gzip
import json
import math
from pathlib import Path
import tempfile

import numpy as np

from . import audit_task, journal, sensory_audit


TEXTS = ("Repeat the last letter of lea", "Repeat the last letter of led",
         "Enter only the final character in lea", "Enter only the final character in led")
LOOK = 8
WINDOW_US = 50_000
HZ = 120
CLOCK = (1080, 0, 91, 26)  # includes the panel clock and immediate neighbors


def target(text):
    """Predeclared Mousepad geometry, in full-screen pixels."""
    return (8 + 9 * (len(text)-1), 86, 9, 18)


def _count(mask, rect):
    x, y, w, h = rect
    return int(mask[y:y+h, x:x+w].sum())


def differences(a, b, rect):
    mask = np.any(a != b, axis=2)
    x, y, w, h = rect
    caret = _count(mask, (x+w, y, 1, h))
    clock = _count(mask, CLOCK)
    inside = _count(mask, rect)
    total = int(mask.sum())
    # Keep a box for residual changes such as a moving pointer. The region
    # names refer to coordinates, not classifications of what caused motion.
    mask[y:y+h, x:x+w] = False
    outside = None
    if total > inside:
        rows, cols = np.nonzero(mask)
        outside = [int(cols.min()), int(rows.min()), int(cols.max()+1), int(rows.max()+1)]
    return dict(changed=total, inside_roi=inside, outside_roi=total-inside,
                caret_column=caret, clock_area=clock, other=total-inside-caret-clock,
                outside_xyxy_exclusive=outside)


def prefix_bounds(rate_pairs):
    """Equal-prior binary upper bounds on ideal independent Poisson channels.

    The squared affinity of independent Poisson observations is exp(-D)
    with D = integral sum (sqrt(rate_a)-sqrt(rate_b))² dt. TV is at most
    sqrt(1-exp(-D)). The first changed rate starts at step.start and the last
    measured instant is step.end inclusive. Old-rate crossings at a boundary
    belong to the preceding interval. Thus each completed interval except
    the last contributes 50,000 µs, the last contributes 49,999 µs.
    """
    def upper(d):
        return (1 + math.sqrt(-math.expm1(-d))) / 2

    result = []
    accumulated = 0.
    for k, (a, b) in enumerate(rate_pairs, 1):
        changed = a != b
        left, right = a[changed].astype(np.float64), b[changed].astype(np.float64)
        divergence = float(np.sum((np.sqrt(left)-np.sqrt(right))**2))
        if k == 1:
            initial = divergence
        elapsed = k*WINDOW_US - 1
        observed = accumulated + divergence * (WINDOW_US-1) / 1e6
        accumulated += divergence * WINDOW_US / 1e6
        result.append(dict(window=k, elapsed_us=elapsed, changed_channels=len(left),
                           l1_hz=float(np.abs(left-right).sum()),
                           constant_first_upper=upper(initial * elapsed / 1e6),
                           recorded_sequence_upper=upper(observed)))
    return result


def _training(folder):
    m = journal.validated(folder)
    c = m["config"]
    expected = dict(seed=61, cells=256, architecture="cortical", fanout=4, distributed=True,
                    keyboard="ad", coding="poisson", resolution=64, rgb=False,
                    plastic=True, feedback=True)
    doc = m["document"]
    if (m["parent"] or m["steps"] != 720 or m.get("act_every", 1) != 1
            or not doc["preopened"] or not doc["fixed_clock"] or doc["name"] != "Aufgabe.txt"
            or m["mode"] != "tap" or m["delay"] != .2
            or any(c.get(k) != v for k, v in expected.items())
            or not math.isclose(c.get("motor_scale") or 0, 8/102, rel_tol=1e-6)
            or audit_task.audit(folder)["task"] != "Explore the keyboard."):
        raise ValueError("unexpected exploration protocol")
    state = m["native"]
    last = list(journal.entries(folder))[-1]
    if (state["offset"] != 720 or last["end"] != 720*WINDOW_US
            or state["last_sent"] != last["sent"]
            or journal.fingerprint(folder / "model.nvm") != state["sha256"]):
        raise ValueError("invalid common source checkpoint")
    return m


def _branch(folder, meta, parent, expected_text):
    doc = meta["document"]
    if (not meta.get("new_environment") or meta["mode"] != "tap" or meta.get("act_every") != LOOK
            or meta["steps"] != 24 or meta["delay"] != .8
            or doc["name"] != "Aufgabe.txt" or not doc["preopened"] or not doc["fixed_clock"]
            or any(meta[key] != parent[key] for key in ("config", "iso", "binary"))
            or audit_task.audit(folder)["task"] != expected_text):
        raise ValueError(f"{folder.name}: unexpected branch or text order")
    with gzip.open(folder / "header.json.gz") as stream:
        header = json.load(stream)
    if (header["window_us"] != WINDOW_US or header["keys"] != ["a", "d"]
            or header["groups"][0] != 64*64):
        raise ValueError("mismatched sensory or motor channels")
    previous = journal.native_feedback(parent, header)
    rows = list(journal.entries(folder))
    for i, row in enumerate(rows):
        start = (parent["native"]["offset"]+i)*WINDOW_US+1
        expected = row["keys"] if (i+1) % LOOK == 0 else []
        if (row["start"] != start or row["end"] != start+WINDOW_US-1
                or row["executed"] != previous or row["sent"] != expected
                or row["keys"] not in ([], ["a"], ["d"])
                or row["t"] > row["decided"] or (i and row["t"] < rows[i-1]["decided"])):
            raise ValueError(f"{folder.name}: invalid time, release or copy at window {i+1}")
        previous = expected
    return rows[:LOOK]


def _pair(folders, histories, text, resolutions):
    rect = target(text)
    frames = {}
    with tempfile.TemporaryDirectory() as work:
        ppm = Path(work) / "camera.ppm"
        for folder, history in zip(folders, histories, strict=True):
            # Validate each branch's own stored copy even if hashes coincide.
            for key in {row["image"] for row in history}:
                journal.restore_frame(folder, key, ppm)
                frame = sensory_audit.read_ppm(ppm)
                if frame.shape != (800, 1280, 3):
                    raise ValueError("expected full 1280 x 800 RGB desktop")
                frames[key] = frame
    windows = []
    for i, rows in enumerate(zip(*histories, strict=True), 1):
        keys = [r["image"] for r in rows]
        a, b = [frames[key] for key in keys]
        stats = differences(a, b, rect)
        drift = [differences(frames[h[0]["image"]], frames[k], rect)
                 for h, k in zip(histories, keys, strict=True)]
        windows.append(dict(window=i, images=keys, captured_us=[r["t"] for r in rows],
                            difference=stats, change_from_first=drift,
                            glyph_only=stats["inside_roi"] > 0 and stats["outside_roi"] == 0))
    bounds = []
    for size in resolutions:
        rates = {k: sensory_audit.features(v, size)["gray"] * np.float32(HZ)
                 for k, v in frames.items()}
        prefixes = prefix_bounds((rates[a], rates[b]) for a, b in (w["images"] for w in windows))
        bounds.append(dict(resolution=size, recorded_grid=size == 64,
                           model_supported=size in sensory_audit.MODEL_SIZES, prefixes=prefixes))
    return dict(branches=[p.name for p in folders], glyph_xywh=rect,
                caret_xywh=(rect[0]+rect[2], rect[1], 1, rect[3]),
                all_glyph_only=all(w["glyph_only"] for w in windows),
                non_glyph_windows=[w["window"] for w in windows if w["difference"]["outside_roi"]],
                missing_contrast=[w["window"] for w in windows if not w["difference"]["inside_roi"]],
                windows=windows, bounds=bounds)


def audit(folders, resolutions=(64,)):
    folders = list(map(Path, folders))
    if len(folders) != 4 or len(set(p.resolve() for p in folders)) != 4:
        raise ValueError("four separate branches required in DELAY.md order")
    sizes = list(dict.fromkeys([64, *resolutions]))
    if not all(n in sensory_audit.RESOLUTIONS for n in sizes):
        raise ValueError("unknown projection")
    meta = [journal.validated(p) for p in folders]
    if not meta[0].get("parent"):
        raise ValueError("the first branch must resume the exploration checkpoint")
    source = Path(meta[0]["parent"])
    source_hash = journal.fingerprint(source / "meta.json")
    if any(not m.get("parent") or Path(m["parent"]).resolve() != source.resolve()
           or m["parent_hash"] != source_hash for m in meta):
        raise ValueError("branches must resume one common exploration checkpoint")
    parent = _training(source)
    histories = [_branch(p, m, parent, text)
                 for p, m, text in zip(folders, meta, TEXTS, strict=True)]
    pairs = [_pair(folders[i:i+2], histories[i:i+2], TEXTS[i], sizes) for i in (0, 2)]
    return dict(source_checkpoint=parent["native"]["sha256"], pending=parent["native"]["last_sent"],
                journals=[m["journal_sha256"] for m in meta], width=1280, height=800,
                clock_xywh=CLOCK, window_us=WINDOW_US, max_rate_hz=HZ, mode="gray",
                interpretation=("Equal-prior upper bounds for ideal independent Poisson channels "
                                "with unknown draws and no side information. Both curves use whole "
                                "screens including any confounds. They do not measure paired seeded "
                                "replay, acquired recognition or task performance."),
                pairs=pairs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("branches", type=Path, nargs=4)
    parser.add_argument("--resolutions", type=int, nargs="+", choices=sensory_audit.RESOLUTIONS,
                        default=[64], help="Additional full-screen grayscale projections")
    args = parser.parse_args()
    print(json.dumps(audit(args.branches, args.resolutions), allow_nan=False, indent=2))
