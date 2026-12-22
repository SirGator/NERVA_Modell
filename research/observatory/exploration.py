"""Summarize exploratory behavior in chronological desktop observation windows."""

import argparse
from collections import Counter
import json
from pathlib import Path

from . import journal
from .live import DESKTOP_BUTTONS, DESKTOP_MOVES


def intervals(rows, pointer, block_windows):
    if block_windows <= 0:
        raise ValueError("use a positive number of observation windows per block")
    seen = set()
    first_patterns = None
    patterns = Counter()
    events = Counter()
    displacing = Counter()
    pointer_actions = Counter()
    previous_action = ()
    previous_image = None
    last_displacement_origin = None
    expected_start = None
    start = end = None
    count = 0

    def finish():
        active = sum(patterns.values())
        concentration = sum(n * n for n in patterns.values())
        returning = patterns.keys() & seen
        return dict(
            windows=count, start_us=start, end_us=end, active_windows=active,
            distinct_patterns=len(patterns), new_patterns=len(patterns) - len(returning),
            returning_patterns=len(returning),
            recurring_first_block_patterns=len(patterns.keys() & (first_patterns or set())),
            effective_patterns=active * active / concentration if concentration else 0.0,
            displacing_directions=dict(sorted(displacing.items())),
            pointer_actions=dict(sorted(pointer_actions.items())),
            **events,
        )

    for row in rows:
        tick = row["start"]
        end = row["end"]
        if end < tick or (expected_start is not None and tick != expected_start):
            raise ValueError("desktop observation clock is not continuous")
        expected_start = end + 1
        if count == 0:
            start = tick
        count += 1
        action = tuple(row["sent"])
        if action:
            patterns[action] += 1
            events["immediate_pattern_repeats"] += action == previous_action
        if previous_image is not None:
            category = "active" if previous_action else "idle"
            events[f"image_comparisons_after_{category}"] += 1
            events[f"changed_images_after_{category}"] += row["image"] != previous_image
        for key in action:
            if key in DESKTOP_MOVES:
                pointer_actions[key] += 1
                target = tuple(min(32767, max(0, p + 1024*d))
                               for p, d in zip(pointer, DESKTOP_MOVES[key], strict=True))
                events["blocked_moves" if target == pointer else "position_changes"] += 1
                if target != pointer:
                    displacing[key] += 1
                    events["position_cycle_returns"] += target == last_displacement_origin
                    last_displacement_origin = pointer
                pointer = target
            if key in DESKTOP_BUTTONS:
                pointer_actions[key] += 1
                button = DESKTOP_BUTTONS[key]
                events["scrolls" if button.startswith("wheel-") else "clicks"] += 1
        events["potentiations"] += row["increase"]
        events["depressions"] += row["decrease"]
        events["formed_synapses"] += row["formed"]
        previous_action = action
        previous_image = row["image"]
        if count == block_windows:
            yield finish()
            if first_patterns is None:
                first_patterns = set(patterns)
            seen.update(patterns)
            patterns.clear()
            events.clear()
            displacing.clear()
            pointer_actions.clear()
            count = 0
    if count:
        yield finish()


def observations(folder, live):
    if not live:
        yield from journal.entries(folder)
        return
    with (folder / "journal.jsonl").open() as stream:
        for i, line in enumerate(stream):
            if not line.endswith("\n"):
                break
            row = json.loads(line)
            if row["i"] != i:
                raise ValueError("gap in journal")
            yield row


def report(folders, block_windows, live=False):
    def manifest(folder, partial=False):
        return (json.loads((folder / "meta.json").read_text()) if partial
                else journal.validated(folder))

    paths = [folder.resolve() for folder in folders]
    parts = [(path, manifest(path, live and index == len(paths) - 1))
             for index, path in enumerate(paths)]
    for index, (_, meta) in enumerate(parts):
        if meta["mode"] not in ("desktop", "desktop-peak"):
            raise ValueError("expected the desktop mouse profile")
        if not (live and index == len(parts) - 1) and meta.get("pointer") is None:
            raise ValueError("exploration metrics require an absolute pointer")
        if index:
            parent = parts[index - 1][0]
            if (meta["parent"] != str(parent) or meta.get("new_environment")
                    or meta.get("parent_hash") != journal.fingerprint(parent / "meta.json")):
                raise ValueError("expected consecutive checkpoints in one environment")

    first = parts[0][1]
    pointer = (16384, 16384)
    if first["parent"] and not first.get("new_environment"):
        parent = Path(first["parent"])
        if first.get("parent_hash") != journal.fingerprint(parent / "meta.json"):
            raise ValueError("parent manifest changed")
        previous_pointer = manifest(parent).get("pointer")
        if previous_pointer is None:
            raise ValueError("the previous checkpoint has no absolute pointer position")
        pointer = tuple(previous_pointer)

    rows = (row for index, (path, _) in enumerate(parts)
            for row in observations(path, live and index == len(parts) - 1))
    return dict(block_windows=block_windows, includes_live_journal=live,
                seed=first["config"]["seed"], plastic=first["config"]["plastic"],
                directories=[str(path) for path in paths],
                intervals=list(intervals(rows, pointer, block_windows)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--block-windows", type=int, default=128)
    parser.add_argument("--live", action="store_true", help="include complete rows of the last live journal")
    args = parser.parse_args()
    print(json.dumps(report(args.folders, args.block_windows, args.live), indent=2))
