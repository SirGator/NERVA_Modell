"""Cross-check compact regular-VM summaries against the full frame and guest ledgers."""

import json
from argparse import ArgumentParser
from collections import Counter
from math import isfinite
from pathlib import Path

from . import visual_frame as frame
from . import visual_guest as guest
from .audit_visual_guest import whole

ARCHIVE = frame.FOLDER / "visual-spacing.json.xz"
WINDOWS = (
    "weight_changed",
    "no_integration",
    "no_signal",
    "no_request",
    "clipped",
    "carry_changed",
    "rounded_only",
    "other",
)


def replay_frames(binary, jobs):
    actual = frame.simulate(binary, jobs, compact=True)
    for result, original in zip(actual, frame.read(frame.ARCHIVE), strict=True):
        summary = result["model"].pop("learning_summary")
        original["model"].pop("learning")
        if result != original:
            raise ValueError("compact and detailed probe runs differ")
        yield {key: result[key] for key in ("seed", "layout", "mode")} | {"summary": summary}


def collect_sessions(directory):
    reference = guest.read(guest.ARCHIVE)
    summaries = {}
    for mode in guest.CONDITIONS:
        observed = guest.collect(directory / mode, mode)
        if mode != "untapped":
            summaries[mode] = observed["report"].pop("learning_summary")
        if observed != reference[mode]:
            raise ValueError(f"{mode} guest changed during observation")
    return summaries


def classify(window, mode):
    rows = window["delayed"]
    if window["weight_changes"]:
        return "weight_changed"
    if not rows:
        return "no_integration"
    if not sum(row["signal_integrations"] for row in rows):
        return "no_signal"
    if not sum(row["requests"] for row in rows):
        return "no_request"
    if any(any(row["clipped"]) for row in rows):
        return "clipped"
    if any(row["carry"][0] != row["carry"][1] for row in rows):
        return "carry_changed"
    if mode != "carry" and all(
        not any(row["carry"]) and row["requested"] == row["rounding"] for row in rows
    ):
        return "rounded_only"
    return "other"


def check(observed, frames, mode):
    rows = [r for f in frames for r in f["delayed"]]
    outcomes = Counter(classify(f, mode) for f in frames)
    counters = ("integrations", "signal_integrations", "requests", "requests_without_change")
    values = {k: sum(row[k] for row in rows) for k in counters}
    values["weight_changes"] = sum(f["weight_changes"] for f in frames)
    if any(not whole(observed[k]) or observed[k] != n for k, n in values.items()):
        raise ValueError("summary counts differ from the detailed contacts")
    if observed["max_request"] != max((row["max_request"] for row in rows), default=0):
        raise ValueError("wrong peak request")
    if observed["windows"] != {k: outcomes[k] for k in WINDOWS}:
        raise ValueError("window assignment differs from the ledger")
    # Both experiments have fixed topology. Every unchanged contact still
    # exists at the end and contributes all its requests to the comparison.
    count = sum(r["requests"] for r in rows if not r["changes"] and mode != "carry")
    if not count:
        if "direct_spacing" in observed:
            raise ValueError("no eligible contact for direct spacing")
        return
    spacing = observed["direct_spacing"]
    n = spacing["below_half_gap"]
    peak = spacing["max_ratio"]
    if (
        spacing["checked_requests"] != count
        or not whole(n)
        or n > count
        or not isfinite(peak)
        or peak <= 0
        or (peak < 1) != (n == count)
    ):
        raise ValueError("inconsistent spacing bound")


def evaluate(data):
    sessions = data["guest"]
    if set(sessions) != set(guest.CONDITIONS) - {"untapped"}:
        raise ValueError("missing or duplicate guest summary")
    originals = guest.read(guest.ARCHIVE)
    for mode, summary in sessions.items():
        check(summary, [r["learning"] for r in originals[mode]["frames"]], mode)

    windows = {mode: Counter() for mode in frame.MODES}
    bounds = {
        layout: {"checked_requests": 0, "below_half_gap": 0, "max_ratio": 0.0}
        for layout in frame.GROUPS
    }
    for actual, ref, task in zip(
        data["frames"], frame.read(frame.ARCHIVE), frame.tasks(), strict=True
    ):
        for row in (actual, ref):
            if (row["seed"], row["layout"], row["mode"]) != task:
                raise ValueError("different experiment order")
        seed, layout, mode = task
        summary = actual["summary"]
        check(summary, [ref["model"]["learning"]], mode)
        if seed == 42:
            continue
        windows[mode].update(summary["windows"])
        if spacing := summary.get("direct_spacing"):
            d = bounds[layout]
            for k in ("checked_requests", "below_half_gap"):
                d[k] += spacing[k]
            d["max_ratio"] = max(d["max_ratio"], spacing["max_ratio"])
    return {"guest": sessions, "new_windows": windows, "new_spacing": bounds}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--binary", type=Path, default=guest.PROGRAM)
    parser.add_argument("--jobs", type=int, choices=range(1, 17), default=1)
    parser.add_argument(
        "--simulate", action="store_true", help="194 Messungen ohne Gast wiederholen"
    )
    parser.add_argument(
        "--guest", type=Path, help="Fünf getrennte VGA-Gäste in einem neuen Ordner starten"
    )
    args = parser.parse_args()
    if args.archive.is_file():
        data = guest.read(args.archive)
    elif args.guest and args.simulate:
        data = {}
    else:
        parser.error("Ein neues Archiv benötigt sowohl --simulate als auch --guest.")
    if args.simulate:
        data["frames"] = list(replay_frames(args.binary, args.jobs))
    if args.guest:
        guest.simulate(args.binary, args.guest, min(args.jobs, 5), summaries=True)
        data["guest"] = collect_sessions(args.guest)
    result = evaluate(data)
    if args.simulate or args.guest:
        guest.save(args.archive, data)
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
