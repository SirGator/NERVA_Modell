"""Read sealed guarded segments and offline probes without touching the guest.

Run from research with python3 -B -m observatory.line_history ../../.nerva-runs/free01
Only segments with a published summary are eligible. Every phase is split into
non-overlapping 50-window bins. A partial tail contributes only to whole-phase
and whole-segment measures. Entropy is empirical, in bits per full pattern
including empty output. A pattern is the unordered set after desktop filtering,
before external motor isolation. Repeats never straddle phases or guest returns.
For the local permutation comparison, bin boundaries also break adjacent pairs.
The 50-window reference shuffles only within each bin to preserve slow changes.
A screen change does not establish its cause or the identity of a running app.
Camera summaries sample the first verified input of each bin, crop 10% off
each side, and count changes of at least 16 luminance units on a 16×10 grid.
Structural snapshots report their own window index. The latest one can predate
the exact ending count, which is independently checked against births and losses.
"""

import argparse
import gzip
import json
import math
import statistics
from collections import Counter
from itertools import pairwise
from pathlib import Path

from PIL import Image

from . import journal, live, open_followup, open_line, partitions, rate_audit
from .open_dynamics import snapshot

BIN = 50
HORIZON = 100
WIDTH = 50000


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path) as stream:
            return json.load(stream)
    return json.loads(path.read_bytes())


def ratio(n, d):
    return round(n / d, 6) if d else None


def entropy(counts):
    total = sum(counts.values())
    return round(-sum(n / total * math.log2(n / total) for n in counts.values()), 6)


def stable(values):
    return {
        "mean": round(statistics.mean(values), 6),
        "sd": round(statistics.pstdev(values), 6),
        "first": values[0],
        "last": values[-1],
        "min": min(values),
        "max": max(values),
    }


def behavior(rows):
    """Pattern counts and a permutation expectation conditional on the observed frequencies."""
    n = len(rows)
    counts = Counter(r["pattern"] for r in rows)
    transitions = [(a, b) for a, b in pairwise(rows) if not b["boundary"]]
    image_counts = Counter(r["image"] for r in rows)
    return {
        "windows": n,
        "delivered": sum(bool(r["sent"]) for r in rows),
        "candidates": n - counts[frozenset()],
        "patterns": len(counts),
        "bits": entropy(counts),
        "peak": max(counts.values()),
        "eligible_pairs": len(transitions),
        "repeats": sum(a["pattern"] == b["pattern"] for a, b in transitions),
        "shuffle_repeat_rate": sum(x * (x - 1) for x in counts.values()) / (n * (n - 1))
        if n > 1
        else None,
        "directions": sum(bool(r["pattern"] & live.DESKTOP_MOVES.keys()) for r in rows),
        "buttons": sum(bool(r["pattern"] & live.DESKTOP_BUTTONS.keys()) for r in rows),
        "keyboard": sum(bool(r["pattern"] - live.DESKTOP_POINTER) for r in rows),
        "blocked": sum(r.get("blocked_motion") is not None for r in rows),
        "distinct_frames": len(image_counts),
        "frame_changes": sum(a["image"] != b["image"] for a, b in transitions),
        "frame_peak": max(image_counts.values()),
        "visual_zero": sum(not r["regions"][0][0] for r in rows),
        "motor_zero": sum(not r["regions"][9][0] for r in rows),
    }


def state(rows):
    n = len(rows)
    visual = sum(r["regions"][0][0] for r in rows)
    core = sum(sum(g[0] for g in r["regions"][1:9]) for r in rows)
    motor = sum(r["regions"][9][0] for r in rows)
    return {
        "visual_spikes_per_window": ratio(visual, n),
        "core_spikes_per_window": ratio(core, n),
        "motor_spikes_per_window": ratio(motor, n),
        "core_per_visual": ratio(core, visual),
        "motor_per_core": ratio(motor, core),
        "movement_per_window": ratio(sum(r["movement"] for r in rows), n),
        "formed": sum(r["formed"] for r in rows),
        "removed": sum(r["removed"] for r in rows),
        "synapses_first": rows[0]["synapses"] - rows[0]["formed"] + rows[0]["removed"],
        "synapses_last": rows[-1]["synapses"],
        "synapses_min": min(r["synapses"] for r in rows),
        "synapses_max": max(r["synapses"] for r in rows),
    }


def complete_bins(rows):
    return [rows[i : i + BIN] for i in range(0, len(rows) - BIN + 1, BIN)]


def matched_bins(bins):
    if not bins:
        return {"bins": 0}
    eligible = sum(b["eligible_pairs"] for b in bins)
    expected = sum(b["eligible_pairs"] * b["shuffle_repeat_rate"] for b in bins)
    return {
        "bins": len(bins),
        "eligible_pairs": eligible,
        "repeats": sum(b["repeats"] for b in bins),
        "expected_repeats_shuffled_within_bins": round(expected, 4),
        "bits": stable([b["bits"] for b in bins]),
        "visual_spikes_per_window": stable([b["visual_spikes_per_window"] for b in bins]),
        "core_spikes_per_window": stable([b["core_spikes_per_window"] for b in bins]),
        "motor_spikes_per_window": stable([b["motor_spikes_per_window"] for b in bins]),
        "movement_per_window": stable([b["movement_per_window"] for b in bins]),
    }


def phase(folder, rows):
    """Course within a phase and low-resolution changes in the central 80% of the screen."""
    parts = complete_bins(rows)
    bins = [behavior(p) | state(p) for p in parts]
    # One verified frame per bin. Coarse pixels reduce small cursor/clock effects.
    previous = None
    changed = []
    luminance = []
    longest = 0
    run = 0
    for i, r in enumerate(rows):
        run = 1 if r["boundary"] or i == 0 or r["image"] != rows[i - 1]["image"] else run + 1
        longest = max(longest, run)
    for start, p in enumerate(parts):
        frame = rate_audit.frame(folder, p[0]["image"])
        w, h = frame.size
        screen = (
            frame.crop((w // 10, h // 10, 9 * w // 10, 9 * h // 10))
            .convert("L")
            .resize((16, 10), Image.Resampling.BOX)
        )
        pixels = screen.tobytes()
        luminance.append(sum(pixels) / len(pixels))
        if previous is not None and not any(
            r["boundary"] for r in rows[(start - 1) * BIN + 1 : start * BIN + 1]
        ):
            changed.append(sum(abs(a - b) >= 16 for a, b in zip(previous, pixels, strict=True)))
        previous = pixels
    return {
        "phase": rows[0]["phase"],
        "isolated": rows[0]["phase"] == 2,
        **behavior(rows),
        **state(rows),
        "longest_identical_frames": longest,
        "sampled_mean_luma": ratio(sum(luminance), len(luminance)),
        "sample_pairs": len(changed),
        "sample_mean_changed_tiles_of_160": ratio(sum(changed), len(changed)),
        "within_bin": matched_bins(bins)
        | {
            k: stable([b[k] for b in bins])
            for k in (
                "patterns",
                "distinct_frames",
                "directions",
                "buttons",
                "blocked",
                "formed",
                "removed",
            )
            if bins
        },
    }


class Contacts:
    """Track every birth after the first observed checkpoint, across segment boundaries."""

    def __init__(self):
        self.live = {}
        self.removed = set()
        self.cohorts = []
        self.size = None

    def begin(self, initial):
        if self.size is not None and self.size != initial:
            raise ValueError("contact total changed across checkpoints")
        self.size = initial
        self.cohorts.append([])

    def update(self, row, detail):
        born, pruned = detail["growth"], detail["pruned"]
        if len(born) != row["formed"] or len(pruned) != row["removed"]:
            raise ValueError("contact events disagree with journal")
        self.size += len(born) - len(pruned)
        if self.size != row["synapses"]:
            raise ValueError("unbalanced contact inventory")
        at = row["end"] // WIDTH
        for edge in pruned:
            if edge in self.removed:
                raise ValueError("repeated pruning")
            self.removed.add(edge)
            if edge in self.live:
                self.live.pop(edge)["death"] = at
        for edge, source, target in born:
            if edge in self.removed or edge in self.live:
                raise ValueError("contact id reused")
            birth = {"birth": at, "pair": (source, target)}
            self.live[edge] = birth
            self.cohorts[-1].append(birth)

    def summarize(self, end):
        stats = []
        for i, cohort in enumerate(self.cohorts, 1):
            eligible = [b for b in cohort if b["birth"] + HORIZON <= end]
            deaths = [b["death"] - b["birth"] for b in cohort if "death" in b]
            stats.append(
                {
                    "segment": i,
                    "births": len(cohort),
                    "pairs": len({b["pair"] for b in cohort}),
                    "surviving": len(cohort) - len(deaths),
                    "eligible": len(eligible),
                    "lost_within_horizon": sum(
                        b.get("death", end + 1) - b["birth"] <= HORIZON for b in eligible
                    ),
                    "median_lifetime_removed_windows": statistics.median(deaths)
                    if deaths
                    else None,
                }
            )
        return {
            "horizon_windows": HORIZON,
            "cohorts": stats,
            "retained_new": len(self.live),
            "lost_from_initial": len(self.removed)
            - sum(s["births"] - s["surviving"] for s in stats),
        }


def probe(path, meta):
    """Recompute the original decision and dose summaries from each saved probe trace."""
    if not path.exists():
        return None
    data = read(path)
    if (data["journal"], data["model"], data["offset"], data["binary"]) != (
        meta["journal_sha256"],
        meta["native"]["sha256"],
        meta["native"]["offset"],
        meta["binary"],
    ):
        raise ValueError("probe does not match checkpoint")
    results = []
    for phase in (1, 3):
        original = data["phases"][meta["apps"][phase]]
        arms = []
        for arm in original["arms"]:
            series = arm["series"]
            if [r["i"] for r in series] != list(range(open_followup.WINDOWS)):
                raise ValueError("wrong probe clock")
            arms.append(open_followup.evaluate(series, arm["dark"]))
        if open_followup.compare(arms) != original or any(a["visual_in_dark"] for a in arms):
            raise ValueError("inconsistent darkness probe")
        results.append(
            {
                "source_phase": phase,
                "prediction": original["prediction"],
                "doses": [
                    {
                        **{
                            k: a[k]
                            for k in ("dark", "silent_in_dark", "first_output_after", "formed")
                        },
                        "pruned": len(a["removed"]),
                        "additional": len(a["additional"]),
                        "missing_from_baseline": len(set(arms[0]["removed"]) - set(a["removed"])),
                    }
                    for a in arms
                ],
            }
        )
    return results


def continuation(folder, parent, previous, observer, transfer):
    meta = journal.validated(folder)
    journal.native_input(folder, meta, observer=observer)
    journal.validate_transfer(meta, previous)
    if (
        bool(meta.get("new_environment")) != transfer
        or ("carried_model" in meta) != transfer
        or not meta.get("display_awake")
        or not meta.get("snapshot")
        or meta.get("stop")
        or meta.get("protocol")
        or meta.get("document")
        or meta.get("task")
        or meta.get("social")
        or not meta.get("return_marker")
        or not meta["steps"]
        or meta["apps"] != list(open_line.APPS)
        or meta.get("rest_phases") != [2]
        or meta["mode"] != "desktop-peak"
        or not meta["config"]["plastic"]
        or not meta["config"]["verify"]
        or Path(meta["parent"]) != parent
        or meta["parent_hash"] != journal.fingerprint(parent / "meta.json")
        or meta["native"]["offset"] != previous["native"]["offset"] + meta["observations"]
        or any(
            meta.get(k) != previous.get(k)
            for k in ("iso", "display_awake", "config", "binary", "mode")
        )
        or (not transfer and meta["return_marker"] != previous["return_marker"])
    ):
        raise ValueError("invalid guarded checkpoint lineage")
    return meta


def segment(folder, number, meta, previous, contacts):
    header = read(folder / "header.json.gz")
    partitions.check_header(meta["config"], header)
    offset = previous["native"]["offset"]
    if (
        header["offset"] != offset
        or header["structure_at"] != offset
        or header["window_us"] != WIDTH
    ):
        raise ValueError("invalid native clock")
    pending = journal.native_feedback(previous, header)
    blocked = previous["native"].get("last_blocked_motion")
    contacts.begin(header["initial"]["synapses"])
    rows = []
    latest = header["initial"]
    latest_at = offset
    returns = {e["index"] for e in meta["guest_returns"]}
    for row in journal.entries(folder):
        i = row["i"]
        phase_id = i // meta["steps"]
        if (
            row["start"] != (offset + i) * WIDTH + 1
            or row["end"] != (offset + i + 1) * WIDTH
            or row["phase"] != phase_id
            or row["app"] != meta["apps"][phase_id]
            or row["identical"] is not True
            or row["executed"] != pending
            or row.get("blocked_feedback") != blocked
            or row["spikes"] != sum(g[0] for g in row["regions"])
        ):
            raise ValueError("model clock, feedback or recording mismatch")
        candidate = live.physical_channels(meta["mode"], header["keys"], row)
        pending = [] if phase_id == 2 else candidate
        blocked = row.get("blocked_motion")
        if row["sent"] != pending or (blocked is not None and blocked not in pending):
            raise ValueError("unexpected physical output")
        row["pattern"] = frozenset(candidate)
        row["boundary"] = i % meta["steps"] == 0 or i in returns
        detail = {"growth": [], "pruned": []}
        if row["formed"] or row["removed"] or row["structure"]:
            detail = read(folder / "windows" / f"{i}.json.gz")
            if row["structure"]:
                latest = detail["structure"]
                latest_at = row["end"] // WIDTH
                if latest["synapses"] != row["synapses"]:
                    raise ValueError("inconsistent structural sample")
        contacts.update(row, detail)
        rows.append(row)
    if len(rows) != meta["observations"] or blocked != meta["native"].get("last_blocked_motion"):
        raise ValueError("incomplete observations or wrong pending motor state")
    sync = read(folder / "sync.json")
    active = [r for r in rows if r["phase"] != 2]
    rest = [r for r in rows if r["phase"] == 2]
    if (
        sync["journal"] != meta["journal_sha256"]
        or sync["model"] != meta["native"]["sha256"]
        or sync["windows"] != len(rows)
        or sync["rest"] != len(rest)
        or sync["delivered"] != sum(bool(r["sent"]) for r in rows)
        or sync["withheld"] != sum(bool(r["pattern"]) for r in rest)
        or sync.get("guest_returns", 0) != len(meta["guest_returns"])
    ):
        raise ValueError("device summary mismatch")
    chunks = [rows[i : i + meta["steps"]] for i in range(0, len(rows), meta["steps"])]

    def summarize(group):
        bins = [
            b
            for i in range(0, len(group), meta["steps"])
            for b in complete_bins(group[i : i + meta["steps"]])
        ]
        return behavior(group) | {
            "within_bin": matched_bins([behavior(b) | state(b) for b in bins])
        }

    phases = [phase(folder, p) for p in chunks]
    seal = read(folder.parent / f"{folder.name}-summary.json")
    if seal["offset"] != meta["native"]["offset"] or any(
        (p["windows"], p["formed"], p["removed"], p["delivered"], p["blocked"])
        != (q["windows"], q["formed"], q["removed"], q["sent"], q["blocked"])
        for p, q in zip(phases, seal["phases"], strict=True)
    ):
        raise ValueError("segment seal mismatch")

    return {
        "segment": number,
        "from_window": offset,
        "to_window": meta["native"]["offset"],
        "journal_sha256": meta["journal_sha256"],
        "model_sha256": meta["native"]["sha256"],
        "capture_seconds": sync["camera_us"] / 1e6,
        "elapsed_seconds": round(meta["completed"] - meta["created"], 3),
        "repeated_video_frames": sync["repeated"],
        "guest_returns": len(meta["guest_returns"]),
        "synapses_at_start": header["initial"]["synapses"],
        "synapses_at_end": contacts.size,
        "retained_observed_births": len(contacts.live),
        "initial_structure": snapshot(header["initial"], offset),
        "latest_structure": snapshot(latest, latest_at),
        "active": summarize(active),
        "isolated": summarize(rest),
        "phases": phases,
    }


def report(root, through=None):
    root = root.resolve()
    observer = root / "bin" / "observe"
    folder = root / "guarded"
    parent = root / "carried"
    previous = journal.validated(parent)
    journal.native_input(parent, previous, observer=observer)
    segments = []
    contacts = Contacts()
    number = 1
    while through is None or number <= through:
        name = f"segment-{number:04d}"
        seal = folder / f"{name}-summary.json"
        if not seal.is_file():
            if any(p.name > seal.name for p in folder.glob("segment-????-summary.json")):
                raise ValueError("gap in sealed segments")
            break
        current = folder / name
        meta = continuation(current, parent, previous, observer, number == 1)
        result = segment(current, number, meta, previous, contacts)
        result["probes"] = probe(root / "probes" / f"{name}.json", meta)
        segments.append(result)
        parent, previous = current, meta
        number += 1
    if through is not None and len(segments) != through:
        raise ValueError("requested a segment that is not sealed")
    if not segments:
        raise ValueError("no sealed guarded segments")
    end = segments[-1]["to_window"]
    start = segments[0]["from_window"]
    return {
        "bin_windows": BIN,
        "window_us": WIDTH,
        "start_offset": start,
        "end_offset": end,
        "observed_seconds": (end - start) * WIDTH / 1e6,
        "observed_windows": end - start,
        "contacts": contacts.summarize(end),
        "segments": segments,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, default=Path("target/line-history/report.json"))
    parser.add_argument("--through", type=int, help="stop at the specified sealed segment")
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(args.root.resolve()):
        parser.error("keep output outside of the observed campaign")
    data = report(args.root, args.through)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    journal.store(args.output, data)
    print(json.dumps({k: data[k] for k in ("observed_windows", "observed_seconds", "end_offset")}))
