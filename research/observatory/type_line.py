"""Read-only Mousepad line check for completed TYPE pairs, a9 then d9.

The two letter templates come only from the first instruction images. Each
line is decoded before comparison with the device log. The compressed camera
tail is checked separately from the lossless pre-decision images.
"""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from . import audit_task, journal, rate_audit, social_test


WORDS = ("a9", "d9")
GRID = {10: (8, 17), 28: (22, 44)}
X, Y = 3, 81
PROMPT, TARGET = 32, 30
CAMERA_ERROR = 5  # maximum mean absolute grayscale error per cell


def line(gray, points):
    if gray.shape != (800, 1280):
        raise ValueError("expected a full 1280 by 800 frame")
    w, h = GRID[points]
    columns = (1279-X)//w
    return gray[Y:Y+h, X:X+columns*w].astype(np.int16)


def split(strip, points):
    """Locate the steady caret independently of the expected output length."""
    w, h = GRID[points]
    dark = np.flatnonzero(strip.max(axis=0) < 50)
    # At 28 pt the caret also covers the preceding cell's white right edge.
    if (len(dark) != (2 if points == 28 else 1) or dark[-1] % w
            or dark[-1]-dark[0]+1 != len(dark)):
        return None, None
    col = int(dark[-1]//w)
    if not PROMPT <= col <= PROMPT+24:
        return None, None
    clean = strip.copy()
    clean[:, dark] = 255
    return clean.reshape(h, -1, w).transpose(1, 0, 2), col


def templates(initial, points):
    cells = []
    for strip in initial:
        row, cursor = split(strip, points)
        if cursor != PROMPT or np.any(row[PROMPT:] != 255):
            return None
        cells.append(row[:PROMPT])
    a, d = cells
    if np.any(np.delete(a != d, TARGET, axis=0)):
        return None
    glyphs = np.stack([a[TARGET], d[TARGET]])
    if (np.min((255-glyphs).mean(axis=(1, 2))) <= 2*CAMERA_ERROR
            or np.abs(glyphs[0]-glyphs[1]).mean() <= 2*CAMERA_ERROR):
        return None
    return cells, glyphs


def decode(strip, points, refs, index, tolerance=0):
    if refs is None:
        return None, "ambiguous_templates"
    prompt, glyphs = refs
    row, caret = split(strip, points)
    if row is None:
        return None, "caret"
    if np.any(np.abs(row[:PROMPT]-prompt[index]).mean(axis=(1, 2)) > tolerance):
        return None, "changed_prompt"
    if np.any((255-row[caret:]).mean(axis=(1, 2)) > tolerance):
        return None, "pixels_after_caret"
    error = np.abs(row[PROMPT:caret, None]-glyphs).mean(axis=(2, 3))
    if np.any((error <= tolerance).sum(axis=1) != 1):
        return None, "ambiguous_cell"
    return "".join("ad"[i] for i in np.argmin(error, axis=1)), None


def captures(clock, start, after):
    """The repeated frames preceding a recorded acquisition are never candidates."""
    last, previous = -1, start-1
    tail = []
    for record in clock:
        n, timestamp, repeats = (record[k] for k in ("frame", "captured", "repeated"))
        if (record["start"] != start or not all(type(v) is int for v in (n, timestamp, repeats))
                or timestamp <= previous or repeats < 0 or last < 0 and repeats or n != last+1+repeats):
            raise ValueError("inconsistent acquisition clock")
        if timestamp > after:
            tail.append(n)
        last, previous = n, timestamp
    return tail[-2:]


def camera(video, indices):
    # Decode untrimmed frames. A YUV420 crop can round the odd origins down.
    first, last = indices
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "1", "-filter_threads", "1",
        "-i", str(video), "-vf", f"select='eq(n,{first})+gte(n,{last})'", "-fps_mode", "passthrough",
        "-frames:v", "3", "-threads", "1", "-pix_fmt", "gray", "-f", "rawvideo", "-"])
    if len(raw) != 2*800*1280:
        raise ValueError("camera or frame count differs from the clock")
    return np.frombuffer(raw, np.uint8).reshape(2, 800, 1280)


def verdict(visible, sent, goal):
    if len(visible) < 2:
        status = "insufficient_captures"
    elif None in visible:
        status = "unreadable"
    elif visible[0] != visible[1]:
        status = "unstable"
    else:
        text = visible[0]
        return dict(status="match" if text == sent else "mismatch", visible_text=text,
                    matches_sent=text == sent, exact_visible=text == goal)
    return dict(status=status, visible_text=None, matches_sent=None, exact_visible=None)


def sensor(folder, row, points):
    frame = rate_audit.frame(folder, row["image"])
    return line(np.asarray(frame.convert("L")), points)


def check(folder, meta, rows, points, refs, index):
    text = ""
    mismatches, unreadable = [], []
    for n, row in enumerate(rows, 1):
        observed, reason = decode(sensor(folder, row, points), points, refs, index)
        if observed is None:
            unreadable.append(dict(window=n, reason=reason))
        elif observed != text:
            mismatches.append(dict(window=n, expected=text, visible=observed))
        if row["sent"] not in ([], ["a"], ["d"]) or row["sent"] != row["keys"]:
            raise ValueError("unexpected A/D transmission")
        text += "".join(row["sent"])

    last_event = json.loads((folder/"actions.jsonl").read_text().splitlines()[-1])["t"]
    clock = folder/"clock.jsonl"
    indices = captures(map(json.loads, clock.read_text().splitlines()), meta["clock"],
                       max(last_event, rows[-1]["decided"]))
    video = folder/"guest.mp4"
    tail = []
    if len(indices) == 2:
        for gray in camera(video, indices):
            seen, reason = decode(line(gray, points), points, refs, index, CAMERA_ERROR)
            tail.append(dict(visible=seen, reason=reason))
    final = verdict([r["visible"] for r in tail], text, WORDS[index][0])
    return dict(folder=folder.name, journal=meta["journal_sha256"], sent=text,
                input_matches=len(rows)-len(mismatches)-len(unreadable),
                input_mismatches=mismatches, unreadable_inputs=unreadable,
                final_frames=indices, camera=tail, clock_sha256=journal.fingerprint(clock),
                video_sha256=journal.fingerprint(video), **final)


def audit(paths):
    paths = [Path(p).resolve() for p in paths]
    if len(paths) != 2 or paths[0] == paths[1]:
        raise ValueError("two completed recordings required, a9 followed by d9")
    parent = Path(journal.validated(paths[0])["parent"])
    original = journal.validated(parent)
    _, metas = social_test.source(paths, original["social"]["arm"])
    points = metas[0]["document"]["steady_type"]
    rows = []
    for p, m, word in zip(paths, metas, WORDS, strict=True):
        if (points not in GRID or m["document"]["steady_type"] != points or m["config"]["keyboard"] != "ad"
                or m["mode"] != "tap" or m["act_every"] != 1 or m["observations"] != 24
                or audit_task.audit(p)["task"] != "Type just the first letter of "+word):
            raise ValueError("wrong typography, task or trial order")
        rows.append(list(journal.entries(p)))
    refs = templates([sensor(p, r[0], points) for p, r in zip(paths, rows, strict=True)], points)
    tests = {word: check(paths[i], metas[i], rows[i], points, refs, i) for i, word in enumerate(WORDS)}
    pair = None if any(t["matches_sent"] is None for t in tests.values()) else all(
        t["matches_sent"] and t["exact_visible"] for t in tests.values())
    return dict(points=points, source=parent.name, templates_valid=refs is not None, tests=tests, pair_success=pair)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs=2, type=Path)
    print(json.dumps(audit(parser.parse_args().paths), indent=2))
