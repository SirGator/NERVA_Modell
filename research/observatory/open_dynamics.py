"""Summarize sealed open desktop blocks without exporting paths, images or keys.

Triples straddle a sent action. Window zero is the neural decision *before*
the device input. The next window receives its action copy and next frame.
Centers may overlap. The signed route sums are arrivals, not causal effects.
Latencies are relative to the beginning of each 50 ms window. sent_first_us
is the first motor pulse supporting a sent channel, not the physical tap time.
Externally suppressed outputs form their own group, distinct from spontaneous
silence. Candidate counts precede the desktop modifier filter and motor gate.
"""

import argparse
import gzip
import json
import math
from collections import Counter, defaultdict, deque
from hashlib import sha256
from pathlib import Path

from .partitions import check_header

WIDTH = 50_000
CORE = range(1, 9)
MOVES = {"kp_2", "kp_4", "kp_6", "kp_8"}
BUTTONS = {"kp_5", "kp_decimal", "kp_7", "kp_1"}
FLOW = ("visual", "local", "cross", "drive", "feedback", "copies")
FIRST = ("core_first_us", "motor_first_us", "sent_first_us")


def mean(total, n):
    return round(total / n, 6) if n else None


def route(index):
    source, target = divmod(index, 11)
    if target in CORE:
        if source in CORE:
            return "local" if source == target else "cross"
        return {0: "visual", 9: "feedback", 10: "copies"}[source]
    if source in CORE and target == 9:
        return "drive"
    return "other"


def snapshot(graph, offset):
    """Complete enabled-edge sums. Individual edges in the header are sampled."""
    if len(graph["routes"]) != 121:
        raise ValueError("missing structure routes")
    edges, weights = Counter(), Counter()
    for index, (n, inhibitory, weight) in enumerate(graph["routes"]):
        if not 0 <= inhibitory <= n or not math.isfinite(weight):
            raise ValueError("invalid structure")
        edges[route(index)] += n
        weights[route(index)] += weight
    return {"at_window": offset, "edges": dict(edges), "weights": dict(weights)}


def read_blocks(folders):
    """Stream windows in model time. Keep the pending copy across block boundaries."""
    previous = layout = pending = blocked = expected = None
    for folder in folders:
        raw = (folder / "meta.json").read_bytes()
        meta = json.loads(raw)
        if not meta.get("completed") or meta["mode"] not in ("desktop", "desktop-peak"):
            raise ValueError("expected a sealed desktop run")
        if previous is not None and (
            meta["parent_hash"] != previous or meta.get("new_environment")
        ):
            raise ValueError("unmatched parent or new environment")
        previous = sha256(raw).hexdigest()
        with gzip.open(folder / "header.json.gz") as stream:
            header = json.load(stream)
        check_header(meta["config"], header)
        offset = header.get("offset", 0)
        if (
            header["window_us"] != WIDTH
            or header["bin_us"] != WIDTH // 10
            or header.get("structure_at", 0) != offset
        ):
            raise ValueError("unsupported time grid")
        current = (
            meta["config"],
            meta["mode"],
            header["keys"],
            header["groups"],
            header.get("hemispheres"),
        )
        if layout is not None and (layout != current or offset != expected):
            raise ValueError("discontinuous layout or model time")
        if pending is None and not offset:
            pending = []
        layout, expected = current, offset
        returns = {e["index"] for e in meta.get("guest_returns", [])}
        yield header, None
        digest = sha256()
        with (folder / "journal.jsonl").open("rb") as stream:
            for i, line in enumerate(stream):
                digest.update(line)
                row = json.loads(line)
                if (row["i"], row["start"], row["end"]) != (
                    i,
                    expected * WIDTH + 1,
                    (expected + 1) * WIDTH,
                ):
                    raise ValueError("discontinuous journal")
                if row["phase"] != i // meta["steps"] or row["app"] != meta["apps"][row["phase"]]:
                    raise ValueError("unexpected external phase")
                row["guest_return"] = i in returns
                row["motor_rest"] = row["phase"] in meta.get("rest_phases", [])
                if row["motor_rest"] and (row["app"] != "continue" or row["sent"]):
                    raise ValueError("external action during motor rest")
                if pending is not None and (
                    row["executed"] != pending or row.get("blocked_feedback") != blocked
                ):
                    raise ValueError("action copy disagrees with last transmission")
                if meta["config"].get("verify") and row["identical"] is not True:
                    raise ValueError("observer twin diverged")
                pending = row["sent"]
                blocked = row.get("blocked_motion")
                expected += 1
                with gzip.open(folder / "windows" / f"{i}.json.gz") as stream:
                    yield row, json.load(stream)
        if (
            digest.hexdigest() != meta["journal_sha256"]
            or expected != offset + meta["observations"]
        ):
            raise ValueError("altered or incomplete journal")
        if "native" in meta and (expected, pending, blocked) != (
            meta["native"]["offset"],
            meta["native"]["last_sent"],
            meta["native"].get("last_blocked_motion"),
        ):
            raise ValueError("invalid saved clock or pending feedback")


class Routes:
    def __init__(self):
        self.by_type = defaultdict(Counter)
        self.matrix = Counter()
        self.gross = Counter()

    def add(self, row, detail):
        counts = Counter()
        seen = set()
        for index, n, positive, negative in detail["traffic"]:
            if (
                index in seen
                or not 0 <= index < 121
                or n <= 0
                or positive < 0
                or negative > 0
                or not math.isfinite(positive - negative)
            ):
                raise ValueError("invalid arrival route")
            seen.add(index)
            kind = route(index)
            counts[kind] += n
            self.by_type[kind].update(arrivals=n, positive=positive, negative=negative)
            if kind in ("local", "cross"):
                self.matrix[index] += n
                self.gross[index] += positive - negative
        if any(counts[k] != row[k] for k in ("feedback", "copies")):
            raise ValueError("motor return path disagrees with journal")
        return {k: counts[k] for k in FLOW}

    def result(self):
        def square(values):
            return [[round(values[11 * i + j], 6) for j in CORE] for i in CORE]

        return {
            "by_type": {k: dict(v) for k, v in self.by_type.items()},
            "octant_arrivals": square(self.matrix),
            "octant_absolute_amplitude": square(self.gross),
        }


class Development:
    def __init__(self, header):
        self.parts = {
            cell: i
            for i, cells in enumerate(header.get("hemispheres", {}).get("parts", []))
            for cell in cells
        }
        layout = header.get("hemispheres", {})
        tissue = layout.get("recipe", {}).get("tissue", "Mixed")
        self.blocks = {}
        if isinstance(tissue, dict):
            sections = next(iter(tissue.values()))
            self.blocks = {
                cell: (i, rank // (len(part) // sections))
                for i, part in enumerate(layout["parts"])
                for rank, cell in enumerate(part)
            }
        self.growth = Counter()
        self.octants = {cell: group for cell, group, *_ in header["cells"] if group in CORE}
        self.new = {}
        self.totals = Counter()
        self.by_group = defaultdict(Counter)
        self.initial = self.latest = snapshot(header["initial"], header.get("structure_at", 0))

    def add(self, row, detail):
        if (
            len(detail["growth"]) != row["formed"]
            or len(detail["pruned"]) != row["removed"]
            or row["structure"] != (detail["structure"] is not None)
        ):
            raise ValueError("structural event totals disagree")
        for key in ("increase", "decrease", "movement", "formed", "removed"):
            self.totals[key] += row[key]
        for edge in detail["pruned"]:
            pair = self.new.pop(edge, None)
            if pair is not None:
                self.totals["removed_from_observed_growth"] += 1
                self.classify(*pair, "removed")
        for edge, a, b in detail["growth"]:
            if edge in self.new:
                raise ValueError("duplicate new contact")
            self.new[edge] = (a, b)
            self.classify(a, b, "formed")
        if detail["structure"] is not None:
            self.latest = snapshot(detail["structure"], row["end"] // WIDTH)

    def classify(self, a, b, event):
        if event == "formed" and a in self.parts and b in self.parts:
            self.growth[self.parts[a], self.parts[b]] += 1
        for name, ids in (
            ("octants", self.octants),
            ("hemispheres", self.parts),
            ("tissue_blocks", self.blocks),
        ):
            if not ids:
                continue
            category = (
                "unknown"
                if a not in ids or b not in ids
                else "within"
                if ids[a] == ids[b]
                else "across"
            )
            self.by_group[name][f"{event}_{category}"] += 1

    def result(self):
        return dict(
            self.totals,
            surviving_observed_growth=len(self.new),
            removed_without_observed_birth=self.totals["removed"]
            - self.totals["removed_from_observed_growth"],
            observed_growth_by_group=dict(self.by_group),
            hemisphere_growth=[
                [self.growth[i, j] for j in sorted(set(self.parts.values()))]
                for i in sorted(set(self.parts.values()))
            ],
            initial=self.initial,
            latest_snapshot=self.latest,
        )


class MotorPulses:
    """Reconstruct arrivals on the readout, including the 1 µs boundary delay."""

    def __init__(self, header):
        self.keys = header["keys"]
        self.base = sum(header["groups"][:9])
        self.pending = None if header.get("offset", 0) else []

    def add(self, row, detail):
        spikes = [
            (t + 1, self.keys[cell - self.base])
            for t, cell in detail["events"]
            if self.base <= cell < self.base + len(self.keys)
        ]
        previous = self.pending
        if len(spikes) < row["regions"][9][0]:
            self.pending = None
            return None
        self.pending = [(t, key) for t, key in spikes if t > row["end"]]
        if previous is None:
            return None
        pulses = [(t, key) for t, key in previous + spikes if t <= row["end"]]
        counts = Counter(key for _, key in pulses)
        if [counts[k] for k in self.keys] != row["motor"] or any(
            not counts[k] for k in row["sent"]
        ):
            raise ValueError("motor pulses disagree with journal")
        return min((t - row["start"] for t, k in pulses if k in row["sent"]), default=None)


def measure(row, detail, groups, routes):
    regions = row["regions"]
    if (
        len(regions) != 11
        or sum(g[0] for g in regions) != row["spikes"]
        or detail["omitted"] < 0
        or (len(detail["events"]) + detail["omitted"] != row["spikes"])
    ):
        raise ValueError("inconsistent regional activity")
    for size, (n, active, first, _, bins) in zip(groups, regions, strict=True):
        if (
            len(bins) != 10
            or sum(bins) != n
            or not 0 <= active <= min(n, size)
            or (first is None) != (n == 0)
            or first is not None
            and not row["start"] <= first <= row["end"]
        ):
            raise ValueError("invalid regional timing")
    x = routes.add(row, detail)
    for name, indices in (("core", CORE), ("motor", [9])):
        x[name + "_hz"] = sum(regions[g][0] for g in indices) * 20 / sum(groups[g] for g in indices)
        first = [regions[g][2] for g in indices if regions[g][2] is not None]
        if first:
            x[name + "_first_us"] = min(first) - row["start"]
        x[name + "_first_bin"] = sum(regions[g][4][0] for g in indices)
    return {
        **x,
        "weight_movement": row["movement"],
        "formed": row["formed"],
        "removed": row["removed"],
    }


def categories(before, center, after):
    if center.get("motor_rest"):
        yield "motor_rest"
        return
    sent = set(center["sent"])
    if not sent:
        yield "idle"
        if not before["sent"] and not after["sent"]:
            yield "quiet_three"
        return
    yield "sent"
    if not before["sent"]:
        yield "onset"
        if not after["sent"]:
            yield "isolated"
    elif set(before["sent"]) == sent:
        yield "repeat"
    else:
        yield "switch"
    if sent & MOVES:
        if "blocked_motion" not in center:
            yield "direction"
        else:
            yield "blocked" if center["blocked_motion"] else "unblocked"
    if sent & {"kp_5", "kp_decimal"}:
        yield "click"
    if sent & {"kp_7", "kp_1"}:
        yield "wheel"
    if sent - MOVES - BUTTONS:
        yield "keyboard"


class Triples:
    """Only centers having both neighbors enter before/decision/after means."""

    def __init__(self):
        self.tail = deque(maxlen=3)
        self.events = defaultdict(Counter)
        self.values = defaultdict(Counter)
        self.denoms = defaultdict(Counter)

    def add(self, row, values):
        self.tail.append((row, values))
        if len(self.tail) != 3:
            return
        (a, _), (b, _), (c, _) = self.tail
        for tag in categories(a, b, c):
            self.events[tag].update(
                n=1, next_image_changed=b["image"] != c["image"], next_active=bool(c["sent"])
            )
            for j, (_, point) in enumerate(self.tail):
                self.values[tag, j].update(point)
                self.denoms[tag, j].update(point.keys())

    def result(self):
        result = {}
        for tag, counts in self.events.items():
            fields = {*self.values[tag, 0], *FIRST}
            result[tag] = dict(
                counts,
                means={
                    key: [
                        mean(self.values[tag, j][key], self.denoms[tag, j][key]) for j in range(3)
                    ]
                    for key in sorted(fields)
                },
                first_us_n={key: [self.denoms[tag, j][key] for j in range(3)] for key in FIRST},
            )
        return {"relative_windows": [-1, 0, 1], "groups": result}


def report(folders):
    summary = Counter(complete_part_windows=0)
    routes = Routes()
    triples = Triples()
    plasticity = None
    rates, maintenance = Counter(), Counter()
    phases = []
    part_spikes = Counter()
    for row, detail in read_blocks(folders):
        if detail is None:
            summary["blocks"] += 1
            groups = row["groups"]
            if plasticity is None:
                plasticity = Development(row)
                pulses = MotorPulses(row)
            elif "structure_at" in row:
                plasticity.latest = snapshot(row["initial"], row["structure_at"])
            continue
        # A session boundary or an externally launched program breaks a triple.
        if not row["i"] or row["phase"] != phases[-1]["phase"]:
            triples.tail.clear()
            phases.append(
                Counter(block=summary["blocks"], phase=row["phase"], start_us=row["start"])
            )
        activity = {
            "windows": 1,
            "sent_windows": int(bool(row["sent"])),
            "candidate_windows": int(bool(row["keys"])),
            "motor_rest_windows": int(row["motor_rest"]),
        }
        summary.update(activity, omitted_spikes=detail["omitted"])
        plasticity.add(row, detail)
        point = measure(row, detail, groups, routes)
        first = pulses.add(row, detail)
        if first is not None:
            point["sent_first_us"] = first
        if row.get("guest_return"):
            triples.tail.clear()
        triples.add(row, point)
        phase = phases[-1]
        phase.update(
            **activity,
            formed=row["formed"],
            removed=row["removed"],
            weight_movement=row["movement"],
            **{kind: point[kind] for kind in FLOW},
            core_spikes=sum(row["regions"][i][0] for i in CORE),
            motor_spikes=row["regions"][9][0],
        )
        if plasticity.parts:
            emitted = Counter(
                plasticity.parts[cell] for _, cell in detail["events"] if cell in plasticity.parts
            )
            if sum(emitted.values()) == sum(region[0] for region in row["regions"][1:9]):
                summary["complete_part_windows"] += 1
                part_spikes.update(emitted)
        for g, region in enumerate(row["regions"]):
            rates[g] += region[0]
            maintenance[g] += region[3]
    if not summary["windows"]:
        raise ValueError("no desktop observations")
    return {
        **summary,
        "window_us": WIDTH,
        "cells": groups,
        "hz_by_group": [
            mean(rates[g] * 20, size * summary["windows"]) for g, size in enumerate(groups)
        ],
        "homeostasis_by_group": [maintenance[g] for g in range(11)],
        "hemisphere_hz_complete_windows": [
            mean(part_spikes[k] * 20, count * summary["complete_part_windows"])
            for k, count in sorted(Counter(plasticity.parts.values()).items())
        ],
        "phases": phases,
        "transmission": routes.result(),
        "plasticity": plasticity.result(),
        "timing": triples.result(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path)
    print(json.dumps(report(parser.parse_args().folders), allow_nan=False, separators=(",", ":")))
