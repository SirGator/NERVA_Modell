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


def load_markers(references):
    samples = []
    for label, saved in references.items():
        reference = saved.copy()
        directory = reference.pop("directory")
        reference["box"] = tuple(reference["box"])
        sample = marker(label, directory, reference["index"], reference["box"])
        if sample.reference != reference:
            raise ValueError(f"visual marker {label} changed")
        samples.append(sample)
    return samples


def first_visible(frame, markers):
    rgb = frame.tobytes()
    return next((sample.label for sample in markers if locate(rgb, frame.size, sample) is not None), None)


def marked_observations(folder, markers, windows):
    previous = None
    count = 0
    for row in journal.entries(folder):
        if row["start"] > row["end"] or (previous and row["start"] != previous["end"] + 1):
            raise ValueError("desktop observation clock is not continuous")
        if previous is None or row["image"] != previous["image"]:
            frame = rate_audit.frame(folder, row["image"])
            pixels = frame.tobytes()
            locations = {sample.label: locate(pixels, frame.size, sample) for sample in markers}
        yield row, locations
        count += 1
        previous = row
    if count != windows:
        raise ValueError("desktop journal has the wrong number of observations")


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
    for row, locations in marked_observations(folder, markers, meta["observations"]):
        for label, series in events.items():
            series.observe(row, locations[label], previous)
        previous = row
    for series in events.values():
        series.finish(at_end=True)
    return dict(
        directory=str(folder.resolve()), observations=meta["observations"],
        journal=meta["journal_sha256"], episodes={
            label: series.confirmed for label, series in events.items()
        },
    )


def recurrence(folder, context, outcome, action, min_windows=2, min_separation=10):
    """Measure repeated next-frame outcomes in a visible context using sent actions."""
    action = tuple(action)
    if context.label == outcome.label or not action or min_windows < 1 or min_separation < 1:
        raise ValueError("recurrence needs two distinct markers, an action and positive windows")
    meta = journal.validated(folder)
    rows = [(tuple(row["sent"]), locations[context.label] is not None, locations[outcome.label] is not None)
            for row, locations in marked_observations(folder, [context, outcome], meta["observations"])]
    categories = ("action", "other", "idle")
    total = {label: dict(opportunities=0, outcomes=0) for label in categories}
    later = {label: dict(opportunities=0, outcomes=0) for label in categories}
    first = None
    repeats = []
    for i, (sent, in_context, has_outcome) in enumerate(rows):
        if not in_context or has_outcome or i + min_windows >= len(rows):
            continue
        observed = all(after[2] for after in rows[i + 1:i + 1 + min_windows])
        category = "action" if sent == action else "other" if sent else "idle"
        total[category]["opportunities"] += 1
        total[category]["outcomes"] += observed
        if first is not None and i - first >= min_separation:
            later[category]["opportunities"] += 1
            later[category]["outcomes"] += observed
            if category == "action" and observed:
                repeats.append(i)
        if observed and category == "action" and first is None:
            first = i
    return dict(directory=str(Path(folder).resolve()), observations=meta["observations"],
                context=context.label, outcome=outcome.label, action=action, min_windows=min_windows,
                min_separation=min_separation, journal=meta["journal_sha256"],
                first_action_index=first, repeated_action_indices=repeats, totals=total, later=later)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--marker", action="append", required=True, nargs=7,
                        metavar=("LABEL", "REFERENCE", "INDEX", "LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--min-windows", type=int, default=2)
    parser.add_argument("--transition", nargs=2, metavar=("CONTEXT", "OUTCOME"))
    parser.add_argument("--action", nargs="+", help="complete sent action in journal order")
    parser.add_argument("--min-separation", type=int, default=10,
                        help="minimum observation windows since the first observed outcome")
    args = parser.parse_args()
    markers = [marker(label, reference, int(index), tuple(map(int, box)))
               for label, reference, index, *box in args.marker]
    report = dict(
        min_windows=args.min_windows,
        markers={sample.label: sample.reference for sample in markers},
    )
    if args.transition:
        by_label = {sample.label: sample for sample in markers}
        if not args.action or any(label not in by_label for label in args.transition):
            parser.error("a transition requires two defined marker labels and an action")
        context, outcome = (by_label[label] for label in args.transition)
        report["recurrence"] = [recurrence(folder, context, outcome, args.action, args.min_windows,
                                           args.min_separation) for folder in args.folders]
    else:
        if args.action:
            parser.error("an action requires a transition")
        report["runs"] = [audit(folder, markers, args.min_windows) for folder in args.folders]
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
