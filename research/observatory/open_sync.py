"""Join neural windows, physical delivery and the two real camera samples around delivery."""

import json
import subprocess
from argparse import ArgumentParser
from bisect import bisect_left, bisect_right
from collections import Counter
from pathlib import Path

from . import journal
from .live import DESKTOP_BUTTONS, DESKTOP_MOVES, DESKTOP_POINTER, physical_channels


def expected(commands, pointer):
    """Expand logged motor channels into the guest's keyboard, tablet and button events."""
    keyboard = [k for k in commands if k not in DESKTOP_POINTER]
    # The adapter records an empty key state even for a pointer-only decision.
    events = [("keys", keyboard)]
    blocked = None
    for code in commands:
        if code in DESKTOP_MOVES:
            target = [
                max(0, min(32767, p + 1024 * d))
                for p, d in zip(pointer, DESKTOP_MOVES[code], strict=True)
            ]
            if target == pointer:
                blocked = code
            events.append(("abs", target))
            pointer = target
        if code in DESKTOP_BUTTONS:
            events.extend(("button", [DESKTOP_BUTTONS[code], down]) for down in [True, False])
    if keyboard:
        events.append(("keys", []))
    return events, pointer, blocked


def lines(path):
    with path.open() as stream:
        return list(map(json.loads, stream))


def sync(folder, output):
    import gzip

    meta = journal.validated(folder)
    journal.native_input(folder, meta)
    pointer = [16384, 16384]
    if meta.get("parent"):
        parent = Path(meta["parent"])
        if journal.fingerprint(parent / "meta.json") != meta["parent_hash"]:
            raise ValueError("unmatched parent")
        pointer = journal.validated(parent)["pointer"]
    with gzip.open(folder / "header.json.gz") as f:
        keys = json.load(f)["keys"]
    frames = lines(folder / "clock.jsonl")
    capture = [c["captured"] for c in frames]
    count = int(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-count_frames",
                "-show_entries",
                "stream=nb_read_frames",
                "-of",
                "csv=p=0",
                folder / "guest.mp4",
            ]
        )
    )
    previous = -1
    for item in frames:
        if item["frame"] != previous + 1 + item["repeated"] or item["start"] != meta["clock"]:
            raise ValueError("discontinuous camera index")
        previous = item["frame"]
    if count != previous + 1 or capture != sorted(capture):
        raise ValueError("wrong number or order of video frames")
    events = lines(folder / "actions.jsonl")
    launches = [e["values"][0] for e in events if e["origin"] == "extern" and e["type"] == "open"]
    if launches != [app for app in meta["apps"] if app != "continue"]:
        raise ValueError("wrong external schedule")
    actions = [e for e in events if e["origin"] == "neuronal"]
    index = last = 0
    totals = Counter()
    for r in journal.entries(folder):
        commanded = physical_channels(meta["mode"], keys, r)
        rest = r["phase"] in meta.get("rest_phases", [])
        if r["sent"] != ([] if rest else commanded):
            raise ValueError("unmatched motor readout")
        spec, pointer, blocked = ([], pointer, None) if rest else expected(r["sent"], pointer)
        received = actions[index : index + len(spec)]
        if [(e["type"], e["values"]) for e in received] != spec or r.get(
            "blocked_motion"
        ) != blocked:
            raise ValueError("wrong physical events or boundary feedback")
        start = received[0]["t"] if received else r["decided"]
        stop = received[-1]["t"] if received else start
        if not (last <= r["t"] <= r["decided"] <= start <= stop):
            raise ValueError("device outside decision interval")
        left = bisect_right(capture, start) - 1
        right = bisect_left(capture, stop)
        if left < 0 or right >= len(capture):
            raise ValueError("no camera bracket")
        entry = {
            "window": r["i"],
            "neural_us": [r["start"], r["end"]],
            "image": r["image"],
            "read_us": r["t"],
            "decision_us": r["decided"],
            "device_us": [start, stop] if spec else None,
            "neuronal_events": [index, index + len(spec)],
            "video_frames": [frames[i]["frame"] for i in (left, right)],
            "video_us": [capture[left], capture[right]],
            "structural_sample": r["structure"],
            "formed": r["formed"],
            "removed": r["removed"],
            "rest": rest,
        }
        print(journal.compact(entry), file=output)
        totals.update(
            windows=1, delivered=bool(r["sent"]), rest=rest, withheld=rest and bool(commanded)
        )
        last = stop
        index += len(spec)
    if index != len(actions) or pointer != meta["pointer"]:
        raise ValueError("unaccounted physical event or final pointer mismatch")
    return dict(
        totals,
        devices=index,
        external=len(events) - index,
        launches=launches,
        video_frames=count,
        repeated=count - len(capture),
        camera_us=capture[-1] - meta["clock"],
        neural_us=50000 * totals["windows"],
        host_s=meta["completed"] - meta["created"],
        journal=meta["journal_sha256"],
        model=meta["native"]["sha256"],
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("timeline", type=Path)
    args = parser.parse_args()
    from tempfile import NamedTemporaryFile

    with NamedTemporaryFile("w", dir=args.timeline.parent) as stream:
        result = sync(args.folder, stream)
        stream.flush()
        args.timeline.hardlink_to(stream.name)
    print(json.dumps(result))
