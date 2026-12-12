"""Locate new classroom replies in recorded sensor frames without OCR.

Window numbers start at one. journal_index starts at zero. Times are host
monotonic microseconds. A pixel match is evidence of displayed text only.
No acknowledgement time or interpretation of the text drives the detector.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from typing import NamedTuple

import numpy as np

from . import journal, rate_audit


class Bubble(NamedTuple):
    role: str
    signature: bytes
    ink: int


def bubbles(rgb):
    """Fixed 1280x800 GTK layout from social/guest.py, excluding the draft.

    Six padding columns avoid the sender label, message and rounded corners.
    In both initial runs the sender labels had 109 and 332 exact ink pixels.
    Require at least 20 for the label and 20 separately in the text body.
    """
    if rgb.shape != (800, 1280, 3):
        raise ValueError("expected the 1280 x 800 classroom")
    padding = rgb[194:648, [47, 48, 163, 164, 839, 840]]
    bands = np.zeros(len(padding), dtype=np.uint8)
    for code, color in enumerate(((230, 245, 244), (241, 236, 248)), 1):
        bands[np.all(padding == color, axis=2).sum(axis=1) >= 5] = code
    edges = np.flatnonzero(np.diff(np.r_[0, bands, 0]))
    result = []
    for a, b in zip(edges, edges[1:]):
        if not bands[a] or a == 0:  # background or clipped top of the scroll view
            continue
        band = rgb[194+a:194+b]
        role, color = ("you", (0, 111, 120)) if bands[a] == 1 else ("reply", (98, 66, 141))
        label = np.all(band[:, 52:160] == color, axis=2).sum()
        body = band[:, 178:836]
        ink = int(np.all(body == (16, 43, 60), axis=2).sum())
        if b-a < 50 or label < 20 or ink < 20:
            role = "uncertain"
        result.append(Bubble(role, sha256(body.tobytes()).digest(), ink))
    return result


def detect(path, rows, submitted, cutoff):
    """Follow one four-key submission until the next submission or cutoff."""
    if not 1 <= submitted <= min(cutoff, len(rows)):
        raise ValueError("submission outside the recorded chat")
    if submitted == min(cutoff, len(rows)):
        return None, "cutoff", None, None

    def view(n):
        return bubbles(np.asarray(rate_audit.frame(path, rows[n-1]["image"])))

    previous = view(submitted)  # input precedes the fourth physical press
    own, guest_window, taps = None, None, 0
    status = "cutoff"
    for n in range(submitted+1, min(cutoff, len(rows))+1):
        current = view(n)
        if current and current[-1].role == "uncertain":
            status = "uncertain_pixels"
        elif current and current[-1].role == "you" and current != previous:
            if own is not None and current[-1] != own:
                return None, "changed_guest", guest_window, None
            if own is None:
                own, guest_window = current[-1], n
        elif (len(current) >= 2 and current[-2].role == "you" and current[-1].role == "reply"):
            if own is not None:
                if current[-2] == own:
                    return n, "guest_then_reply", guest_window, current[-1].ink
                return None, "unmatched_guest", guest_window, None
            if current != previous:
                # The midpoint pause may put both new rows into one frame.
                # Require the older visible rows to continue the exact history.
                overlap = current[:-2]
                if (not previous and not overlap) or (len(overlap) >= 2
                        and previous[-len(current):] != current
                        and previous[-len(overlap):] == overlap and overlap[-1].role == "reply"
                        and all(b.role != "uncertain" for b in overlap)):
                    return n, "pair_in_one_frame", n, current[-1].ink
                status = "uncertain_history"
        taps += bool(rows[n-1]["sent"])
        if taps == 4:
            if status == "cutoff":
                status = "next_submission"
            break
    return None, status, guest_window, None


def first_display(path, rows, submitted, cutoff):
    """Return a one-based sensor window, or None without a supported match."""
    return detect(Path(path), rows, submitted, cutoff)[0]


def audit(path, ids=None):
    path = Path(path)
    meta = journal.validated(path)
    room = meta["social"]
    cutoff = room["midpoint"] if room["arm"] == "mixed" else meta["observations"]
    if (room["auto_send"] != 4 or room["arm"] not in ("interactive", "mixed")
            or not 1 <= cutoff <= meta["observations"]):
        raise ValueError("expected four-key conversation turns")
    rows = list(journal.entries(path))
    log = path/"dialogue.jsonl"
    if len(rows) != meta["observations"] or journal.fingerprint(log) != meta["dialogue_sha256"]:
        raise ValueError("incomplete or changed recording")
    events = list(map(json.loads, log.read_text().splitlines()))
    requests = [e for e in events if e["type"] == "request"]
    shown = {e["id"]: e["t"] for e in events if e["type"] == "shown"}
    presses = [(i, r["sent"][0]) for i, r in enumerate(rows[:cutoff], 1) if r["sent"]]
    if len(requests) != len(presses)//4:
        raise ValueError("turns differ from physical submissions")
    turns = []
    for i, request in enumerate(requests):
        group = presses[4*i:4*i+4]
        submitted, key = group[-1][0], request["id"]
        if key != i+1 or request["text"] != "".join(k for _, k in group):
            raise ValueError("submission ID or content differs")
        if ids and key not in ids:
            continue
        window, status, guest, ink = detect(path, rows, submitted, cutoff)
        index = window-1 if window else None
        turns.append(dict(id=key, submitted=submitted, guest_window=guest, display_window=window,
                          journal_index=index, frame_t=rows[index]["t"] if window else None,
                          shown_t=shown.get(key), status=status, text_pixels=ink))
    if ids and len(set(ids)) != len(turns):
        raise ValueError("requested ID not submitted in this session")
    return dict(folder=path.name, cutoff=cutoff, incomplete_draft_keys=len(presses) % 4,
                matched=sum(t["display_window"] is not None for t in turns), turns=turns)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--ids", nargs="+", type=int, help="only these one-based submission IDs")
    args = parser.parse_args()
    print(json.dumps([audit(p, args.ids) for p in args.folders], indent=2))
