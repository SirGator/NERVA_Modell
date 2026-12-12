"""Passive A/D contrast on two isolated recordings of the same saved state.

The shared feedback prefix includes the input to the first different action.
Later outputs may reflect different actions. Window and press numbers start at
one, channel IDs at zero. The measured rectangle is used only for scoring.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from . import delay_pixels, journal, rate_audit, rest_audit, rest_test, sensory_audit, social_test


def still_bounds(frames):
    """Repeat each first full screen at its constant rates, without cropping."""
    bounds = {}
    for size in (32, 64, 128, 256):
        a, b = [sensory_audit.features(f, size)["gray"]*np.float32(delay_pixels.HZ) for f in frames]
        series = delay_pixels.prefix_bounds([(a, b)]*24)
        points = [dict(window=s["window"], elapsed_us=s["elapsed_us"],
                       upper=s["constant_first_upper"]) for s in (series[0], series[7], series[23])]
        bounds[str(size)] = dict(recorded_grid=size == 64, changed_channels=series[0]["changed_channels"],
                                 channel_ids=np.flatnonzero(a != b).tolist(),
                                 l1_hz=series[0]["l1_hz"], bounds=points)
    return dict(model="Equal priors, ideal independent Poisson channels with unknown draws and no "
                "side information. Full-screen upper bounds, not measured accuracy or a bound on "
                "paired seeded replay.", max_rate_hz=delay_pixels.HZ, grids=bounds)


def motor(left, right):
    """Separate pulse trains, the decoder, and the same actions without pauses."""
    pairs = list(zip(left, right, strict=True))
    if len(pairs) != 24 or any(not r["released"] or r["keys"] != r["sent"] for p in pairs for r in p):
        raise ValueError("expected 24 unrestricted A/D windows")

    def first(field, same_count=False):
        return next((i for i, (a, b) in enumerate(pairs, 1)
                     if a[field] != b[field] and (not same_count or a["motor"] == b["motor"])), None)

    timed = ["".join((r["sent"] or ["-"])[0] for r in run) for run in (left, right)]
    presses = [t.replace("-", "") for t in timed]
    action = first("sent")
    end = action or 24
    if any(a["executed"] != b["executed"] for a, b in pairs[:end]):
        raise ValueError("action copies diverge before output")
    ordinal = rest_test.first_change(*presses)
    return dict(first_counts=first("motor"), first_pulse_train=first("arrivals_us"),
                first_timing_equal_counts=first("arrivals_us", True),
                first_action=action, first_press_difference=ordinal, first_copy=first("executed"),
                common_output_windows=action-1 if action else 24,
                common_presses=ordinal-1 if ordinal else len(presses[0]),
                checked_through=end, traces=timed, presses=presses)


def frames(paths, rows, rect, end):
    x, y, w, h = rect
    if not (0 <= x < x+w <= 1280 and 0 <= y < y+h <= 800):
        raise ValueError("invalid glyph rectangle")
    windows = []
    for i in range(end):
        keys = [r[i]["image"] for r in rows]
        pair = [np.asarray(rate_audit.frame(p, key)) for p, key in zip(paths, keys, strict=True)]
        if any(f.shape != (800, 1280, 3) for f in pair):
            raise ValueError("expected full 1280 by 800 RGB desktops")
        if i == 0:
            still = still_bounds(pair)
        diff = delay_pixels.differences(*pair, rect)
        # A following cell can contain more of the task, e.g. the 9 of a9.
        diff["adjacent_column"] = diff.pop("caret_column")
        box = diff["outside_xyxy_exclusive"]
        # A geometric description only. This does not identify a cursor.
        column = bool(box and box[2]-box[0] == 1 and box[1] == y and box[3] == y+h
                      and diff["outside_roi"] == h)
        windows.append(dict(window=i+1, images=keys, single_column=column,
                            glyph_only=diff["inside_roi"] > 0 and not diff["outside_roi"], **diff))
    bad = [r["window"] for r in windows if not r["glyph_only"]]
    return dict(glyph_xywh=rect, windows=windows, still=still, all_glyph_only=not bad,
                clean_prefix=bad[0]-1 if bad else end,
                missing_contrast=[r["window"] for r in windows if not r["inside_roi"]],
                non_glyph_windows=[r["window"] for r in windows if r["outside_roi"]],
                single_column_windows=[r["window"] for r in windows if r["single_column"]])


def audit(paths, rect, tasks):
    paths = [Path(p).resolve() for p in paths]
    if len(paths) != 2 or paths[0] == paths[1]:
        raise ValueError("two distinct test folders required")
    a, d = tasks
    changes = [i for i, (x, y) in enumerate(zip(a, d, strict=True)) if x != y]
    if (len(changes) != 1 or {a[changes[0]].lower(), d[changes[0]].lower()} != {"a", "d"}
            or changes[0] and a[changes[0]-1].isalnum()):
        raise ValueError("expected one A/D difference at the start of a token")
    parent = Path(journal.validated(paths[0])["parent"])
    original = journal.validated(parent)
    source, metas = social_test.source(paths, original["social"]["arm"])
    cfg = source["config"]
    if (cfg["resolution"] != 64 or cfg["rgb"] or cfg["coding"] != "poisson"
            or any(t["act_every"] != 1 or t["observations"] != 24 or t["mode"] != "tap"
                   or "dialogue_sha256" in t or not isinstance(t.get("guest_devices"), list) for t in metas)):
        raise ValueError("unexpected sensing or test protocol")
    runs = [rest_audit.audit(p) for p in paths]
    rows = [list(journal.entries(p)) for p in paths]
    if [r["task"] for r in runs] != list(tasks) or any(t["identical"] is not True for run in rows for t in run):
        raise ValueError("wrong task order or observer mismatch")
    comparison = motor(*(r["decisions"] for r in runs))
    pixels = frames(paths, rows, rect, comparison["checked_through"])
    return dict(source=parent.name, checkpoint=source["native"]["sha256"], pending=source["native"]["last_sent"],
                tasks=tasks, journals=[r["journal"] for r in runs], motor=comparison, **pixels)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs=2)
    parser.add_argument("--rect", type=int, nargs=4, required=True, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--tasks", nargs=2, required=True)
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, allow_nan=False))
