"""Secondary check of unchanged images after movement commands. No new model runs."""

import argparse
import gzip
import json
from collections import Counter
from pathlib import Path
from statistics import median

from .archive import check, validate
from .vm import DIRECTIONS, HEIGHT, WIDTH


def evaluate(events):
    cfg = validate(events)
    steps = [e for e in events if e["kind"] == "live"]
    next_frames = steps[1:] + [next(e for e in events if e["kind"] == "tail")]
    received = "".join(e["value"] for e in events if e["kind"] == "received")
    letters = "".join(e["applied"] for e in steps if e["applied"] in ("a", "b"))
    xy = (WIDTH // 2, HEIGHT // 2)
    counts, unchanged, moved = Counter(), Counter(), Counter()
    intervals = []
    for frame, after in zip(steps, next_frames, strict=True):
        intervals.append(after["captured_us"] - frame["captured_us"])
        direction = frame["applied"]
        if direction in DIRECTIONS:
            dx, dy = DIRECTIONS[direction]
            want = (min(WIDTH - 81, max(80, xy[0] + dx)), min(HEIGHT - 121, max(120, xy[1] + dy)))
            blocked = want == xy
            xy = want
            if blocked:
                counts[direction] += 1
            if frame["rgb"] == after["rgb"]:
                (unchanged if blocked else moved)[direction] += 1
        check(tuple(frame["xy"]) == xy, "unexpected physical position request")
    return {
        "steps": cfg["steps"],
        "keys_equal": received == letters,
        "blocked": dict(counts),
        "blocked_unchanged": dict(unchanged),
        "moving_unchanged": dict(moved),
        "interval_us": {"min": min(intervals), "median": median(intervals), "max": max(intervals)},
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    folder = p.parse_args().folder
    with gzip.open(folder / "journal.jsonl.gz", "rt") as source:
        print(json.dumps(evaluate([json.loads(row) for row in source]), indent=2))
