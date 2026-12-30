"""Plan neural time horizons and inspect a sealed desktop lineage without running a VM."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path

WINDOW_US = 50_000
BLOCK_WINDOWS = 12_000
HOURS = (1, 6, 24, 72, 7 * 24, 30 * 24)


def plan(progress=None, delay=0.4):
    """The proposed delay is a pacing budget, independent of any observed runtime."""
    if not math.isfinite(delay) or delay <= 0:
        raise ValueError("the proposed delay must be positive and finite")
    done = progress["windows"] if progress is not None else 0
    levels = []
    previous = 0
    for hours in HOURS:
        windows = hours * 3600 * 1_000_000 // WINDOW_US
        blocks, remainder = divmod(windows, BLOCK_WINDOWS)
        if remainder:
            raise ValueError("horizon is not a whole number of standard blocks")
        levels.append(
            {
                "hours": hours,
                "windows": windows,
                "blocks": blocks,
                "blocks_since_previous": blocks - previous,
                "remaining_windows": max(0, windows - done),
                "nominal_host_seconds": windows * delay,
                "model_time_reached": done >= windows if progress is not None else None,
            }
        )
        previous = blocks
    return {
        "window_us": WINDOW_US,
        "standard_block_windows": BLOCK_WINDOWS,
        "planning_delay_seconds": delay,
        "horizons": levels,
        "observed": progress,
    }


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected a nonnegative integer count or timestamp")
    return value


def measure(folder, meta, offset):
    """Bounded by a single block. Check the physical handover and every neural window."""
    from . import audit_task, journal

    devices = audit_task.audit(folder)
    if devices["windows"] != meta["observations"] or (
        meta["config"].get("verify") and devices.get("twin_matches", 0) != devices["windows"]
    ):
        raise ValueError("unmatched device or observer twin windows")
    totals = Counter(
        windows=devices["windows"],
        opportunities=devices.get("opportunities", 0),
        active_outputs=devices.get("active_outputs", 0),
    )
    last = count(meta["clock"])
    for row in journal.entries(folder):
        start = (offset + row["i"]) * WINDOW_US
        if count(row["start"]) != start + 1 or count(row["end"]) != start + WINDOW_US:
            raise ValueError("interrupted neural clock")
        if not last <= count(row["t"]) <= count(row["decided"]):
            raise ValueError("unordered monotonic host observations")
        last = row["decided"]
        for key in ("model_us", "formed", "removed", "spikes"):
            totals[key] += count(row[key])
    # The final release, snapshot and shutdown happen after this boundary.
    totals["clock_to_last_decision_us"] = last - meta["clock"]
    return totals


def progress(campaigns):
    """Count only the contiguous, checked prefix. Never infer time from block names."""
    from . import continuous, journal

    if not campaigns:
        raise ValueError("supply at least one campaign")
    totals = Counter()
    parent = state = first_created = last_completed = None
    status = "sealed"
    for campaign in campaigns:
        if status != "sealed":
            raise ValueError("cannot continue past an unfinished plan or stop marker")
        campaign = campaign.resolve()
        entry = json.loads((campaign / "campaign.json").read_text())
        source = Path(entry["source"])
        if journal.fingerprint(source / "meta.json") != entry["source_hash"]:
            raise ValueError("changed campaign source")
        if parent is None:
            parent = source
            state = entry["state"]
            previous = continuous.checkpoint(source)
            initial = count(previous["native"]["offset"])
        if source != parent or state != entry["state"] or previous.get("stop") is not None:
            raise ValueError("campaigns must follow the same desktop and checkpoint in order")
        if (
            not count(entry["blocks"])
            or not count(entry["windows"])
            or (not math.isfinite(entry["delay"]) or entry["delay"] <= 0)
        ):
            raise ValueError("invalid campaign plan")
        for i in range(1, entry["blocks"] + 1):
            folder, complete = continuous.attempt(campaign, i)
            if not complete:
                status = "unsealed"
                break
            meta = continuous.continuation(folder, parent, previous, entry["windows"])
            if meta.get("new_environment") or meta["delay"] != entry["delay"]:
                raise ValueError("new environment or unexpected delay")
            created, completed = meta["created"], meta["completed"]
            if not (
                math.isfinite(created) and math.isfinite(completed) and created <= completed
            ) or (last_completed is not None and created < last_completed):
                raise ValueError("inconsistent wall clock across blocks")
            if first_created is None:
                first_created = created
            last_completed = completed
            totals["sealed_blocks"] += 1
            totals["block_calendar_seconds"] += completed - created
            totals.update(measure(folder, meta, initial + totals["windows"]))
            parent, previous = folder, meta
            if meta.get("stop") is not None:
                status = "visual_stop"
                break
    final = count(previous["native"]["offset"])
    if final != initial + totals["windows"]:
        raise ValueError("different elapsed times in journals and checkpoints")
    span = last_completed - first_created if first_created is not None else None
    elapsed = totals["windows"] * WINDOW_US
    return {
        "status": status,
        "sealed_blocks": totals["sealed_blocks"],
        "source_windows": initial,
        "windows": totals["windows"],
        "model_elapsed_us": elapsed,
        "model_age_us": final * WINDOW_US,
        "host": {
            "calendar_span_seconds": span,
            "model_seconds_per_calendar_second": elapsed / 1_000_000 / span if span else None,
            "block_calendar_seconds": totals["block_calendar_seconds"],
            "clock_to_last_decision_us": totals["clock_to_last_decision_us"],
            "model_compute_us": totals["model_us"],
        },
        "guest_seconds": None,
        "observations": {
            k: totals[k] for k in ("opportunities", "active_outputs", "spikes", "formed", "removed")
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "campaigns", nargs="*", type=Path, help="continuous campaigns, oldest first"
    )
    parser.add_argument(
        "--delay", default=0.4, type=float, help="hypothetical host interval per window, in seconds"
    )
    args = parser.parse_args()
    measured = progress(args.campaigns) if args.campaigns else None
    print(json.dumps(plan(measured, args.delay), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
