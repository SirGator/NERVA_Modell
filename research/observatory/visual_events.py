"""Find persistent, named pixel patterns in archived observation frames.

Each marker is an exact RGB rectangle from a verified reference frame. A
marker can move with a window. An obscured marker or different styling can
break a match, so the results describe visible occurrences only.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from typing import NamedTuple

from . import journal, rate_audit


class Marker(NamedTuple):
    label: str
    width: int
    rows: tuple[bytes, ...]
    anchor: int
    reference: dict


def marker(label, folder, index, box):
    folder = Path(folder)
    meta = journal.validated(folder)
    if not 0 <= index < meta["observations"]:
        raise ValueError("marker reference is outside the journal")
    row = next(row for row in journal.entries(folder) if row["i"] == index)
    frame = rate_audit.frame(folder, row["image"])
    left, top, right, bottom = box
    if not (0 <= left < right <= frame.width and 0 <= top < bottom <= frame.height):
        raise ValueError("marker rectangle is outside the reference frame")
    sample = frame.crop(box)
    if all(low == high for low, high in sample.getextrema()):
        raise ValueError("marker must contain a visible pattern")
    payload = sample.tobytes()
    stride = sample.width * 3
    rows = tuple(payload[i:i+stride] for i in range(0, len(payload), stride))
    # Prefer the row with the most different colours to reject candidates
    # quickly. All rows must still match at the accepted location.
    anchor = max(range(len(rows)), key=lambda i: len(set(zip(
        rows[i][::3], rows[i][1::3], rows[i][2::3], strict=True,
    ))))
    return Marker(label, sample.width, rows, anchor, dict(
        journal=meta["journal_sha256"], frame=row["image"], index=index,
        box=box, rgb_sha256=sha256(payload).hexdigest(),
    ))


def locate(rgb, size, sample):
    """Return one exact occurrence, disallowing matches that wrap a row."""
    width, height = size
    stride = 3 * width
    pattern = sample.rows[sample.anchor]
    hit = rgb.find(pattern)
    while hit != -1:
        y, x = divmod(hit, stride)
        first_y = y - sample.anchor
        if (x % 3 == 0 and x + len(pattern) <= stride and
                0 <= first_y <= height - len(sample.rows)):
            start = first_y * stride + x
            if all(rgb.startswith(row, start + i * stride)
                   for i, row in enumerate(sample.rows)):
                return (x // 3, first_y)
        hit = rgb.find(pattern, hit + 1)
    return None


class Occurrences:
    def __init__(self, min_windows):
        self.min_windows = min_windows
        self.current = None
        self.confirmed = []

    def observe(self, row, location, previous):
        if location is None:
            self.finish()
            return
        if self.current is None:
            self.current = dict(
                first_index=row["i"], first_frame=row["image"],
                first_location=location, first_start_us=row["start"],
                preceding_action=None if previous is None else dict(
                    index=previous["i"], frame=previous["image"], sent=previous["sent"],
                ),
            )
        self.current.update(last_index=row["i"], last_end_us=row["end"])

    def finish(self, at_end=False):
        if self.current is not None:
            count = self.current["last_index"] - self.current["first_index"] + 1
            if count >= self.min_windows:
                self.confirmed.append(dict(
                    self.current, windows=count, present_at_end=at_end,
                ))
            self.current = None


def audit(folder, markers, min_windows=2):
    folder = Path(folder)
    events = {sample.label: Occurrences(min_windows) for sample in markers}
    if not events or len(events) != len(markers) or min_windows < 1:
        raise ValueError("provide distinct markers and a positive persistence window")
    meta = journal.validated(folder)
    previous = None
    for row in journal.entries(folder):
        if row["start"] > row["end"] or (previous and row["start"] != previous["end"] + 1):
            raise ValueError("desktop observation clock is not continuous")
        if previous is None or row["image"] != previous["image"]:
            frame = rate_audit.frame(folder, row["image"])
            pixels = frame.tobytes()
            locations = {sample.label: locate(pixels, frame.size, sample)
                         for sample in markers}
        for label, series in events.items():
            series.observe(row, locations[label], previous)
        previous = row
    if previous is None or previous["i"] + 1 != meta["observations"]:
        raise ValueError("desktop journal has the wrong number of observations")
    for series in events.values():
        series.finish(at_end=True)
    return dict(
        directory=str(folder.resolve()), observations=meta["observations"],
        journal=meta["journal_sha256"], episodes={
            label: series.confirmed for label, series in events.items()
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--marker", action="append", required=True, nargs=7,
                        metavar=("LABEL", "REFERENCE", "INDEX", "LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--min-windows", type=int, default=2)
    args = parser.parse_args()
    markers = [marker(label, reference, int(index), tuple(map(int, box)))
               for label, reference, index, *box in args.marker]
    print(json.dumps(dict(
        min_windows=args.min_windows,
        markers={sample.label: sample.reference for sample in markers},
        runs=[audit(folder, markers, args.min_windows) for folder in args.folders],
    ), indent=2))


if __name__ == "__main__":
    main()
