"""Audit the archived motor controls. Only simulation needs Pillow, Rust and Python 3.14."""

import json
import math
import re
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median

from sensory_organization.trials import read

from . import motor_input as study

LABELS = ("fixed", "g50", "g35", "release")
IMAGES = ("vga", "black")
COUNTS = ("core_spikes", "motor_spikes", "outputs", "formed", "removed")
SIZES = ("individual", "gzip", "zstd", "raw")


def count(n):
    if type(n) is not int or n < 0:
        raise ValueError("invalid count")
    return n


def fingerprint(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("invalid fingerprint")


def action(keys, layout):
    if not isinstance(keys, list) or len(keys) != len(set(keys)) or not set(keys) <= layout:
        raise ValueError("unknown or duplicate key")
    return tuple(sorted(keys))


def state(panel, layout, distributed):
    targets = panel["targets"]
    if len(layout) != 105 or set(targets) != layout:
        raise ValueError("different motor assignment")
    cells = []
    for t in targets.values():
        s = t["local_state"]
        if (
            count(t["total"]) != (1 if distributed else 8)
            or count(t["positive"]) != count(t["prior_positive"])
            or t["positive"] > t["total"]
            or t["prior_mass"] != t["mass"]
            or not 0 <= t["max"] <= min(2, t["mass"])
            or t["mass"] > 2 * t["total"]
            or not math.isfinite(t["mass"])
            or not 0 <= t["initial_mass"] <= 2 * t["total"]
            or not all(math.isfinite(x) for x in s.values())
            or min(s["input_rate"], s["firing_rate"]) < 0
            or not -10 <= s["current"] <= 20
            or not 0 <= s["structural_drive"] <= 3
        ):
            raise ValueError("different motor inputs or invalid state")
        cells.append(s)
    negative = [s for s in cells if s["current"] < 0]
    if len(negative) != count(panel["changed"]):
        raise ValueError("incomplete current recovery")
    return {
        "negative": len(negative),
        "eligible": sum(s["firing_rate"] < 8 and 35 <= s["input_rate"] < 50 for s in negative),
        "below35": sum(s["input_rate"] < 35 for s in cells),
        "at_cap": sum(s["structural_drive"] == 3 for s in cells),
        "initial_mass": sum(t["initial_mass"] for t in targets.values()),
        "mass": sum(t["mass"] for t in targets.values()),
        **{
            k: median(s[k] for s in cells)
            for k in ("input_rate", "firing_rate", "current", "structural_drive")
        },
    }


def responses(panel, ordered, image, images=IMAGES):
    label = images.index(image)
    layout = set(ordered)
    index = {k: i for i, k in enumerate(ordered)}
    if set(panel["responses"]) != set(study.ARMS):
        raise ValueError("missing intervention")
    result, outputs, pulses = {}, {}, {}
    for arm, k in zip(study.ARMS, LABELS, strict=True):
        rows = panel["responses"][arm]
        if len(rows) != len(images) or len(rows[label]) != study.LOOK:
            raise ValueError("different panel size")
        codes = outputs[k] = []
        vectors = pulses[k] = []
        for trial in rows[label]:
            motor = trial["motor"]
            keys = action(trial["keys"], layout)
            if (
                len(motor) != len(layout)
                or any(count(n) > 5 for n in motor)
                or any(motor[index[key]] == 0 for key in keys)
                or (k in ("g35", "g50") and not -10 <= trial["mean_motor_current"] <= 20)
            ):
                raise ValueError("invalid motor response")
            codes.append(keys)
            vectors.append(motor)
        result[k] = {
            "outputs": sum(map(bool, codes)),
            "spiking": sum(map(any, vectors)),
            "distinct": len(set(codes) - {()}),
            "spikes": sum(map(sum, vectors)),
            # A single repeated output can hide the silence of the other cells.
            "spiking_cells": sum(map(any, zip(*vectors, strict=True))),
            "selected_channels": len({key for code in codes for key in code}),
        }
        if k in ("g35", "g50"):
            result[k]["final_current"] = rows[label][-1]["mean_motor_current"]
    for k in ("g35", "g50", "release"):
        ref = "fixed" if k == "release" else ("g50" if k == "g35" else "fixed")
        result[k + "_vs_" + ref] = {
            "gain": result[k]["outputs"] - result[ref]["outputs"],
            "keys": sum(x != y for x, y in zip(outputs[k], outputs[ref], strict=True)),
            "vectors": sum(x != y for x, y in zip(pulses[k], pulses[ref], strict=True)),
        }
    return result


def line(case, record):
    seed, r, d = case
    cfg = {
        "architecture": "cortical",
        "cells": 256,
        "coding": "poisson",
        "desktop_button_regulation": True,
        "desktop_direction_regulation": True,
        "distributed": d,
        "fanout": 4,
        "feedback": True,
        "keyboard": "full",
        "motor_scale": None,
        "pair_stdp": False,
        "plastic": True,
        "resolution": r,
        "rgb": False,
        "seed": seed,
        "split_desktop_motor": True,
        "verify": True,
        "visual_exposure": True,
    }
    if record["config"] != cfg:
        raise ValueError("model configuration or seed changed")
    start, previous, keys = 0, [], None
    sizes = Counter()
    counts = Counter()
    points = {}
    for end, run in zip(study.STOPS, record["checkpoints"], strict=True):
        fingerprint(run["checkpoint"])
        fingerprint(run["panel"]["native"])
        layout = set(run["keys"])
        if (
            run["start"] != start
            or run["end"] != end
            or run["previous"] != previous
            or len(run["windows"]) != end - start
            or (keys and run["keys"] != keys)
            or len(run["keys"]) != 105
            or len(run["packets"]) * study.PACKET != end - start
        ):
            raise ValueError("missing window, feedback, key or packet")
        keys = run["keys"]
        for packet in run["packets"]:
            fingerprint(packet["sha256"])
            for name in SIZES:
                n = count(packet[name])
                if not n:
                    raise ValueError("empty packet")
                sizes[name] += n
        windows = run["windows"]
        for core, motor, choice, formed, removed in windows:
            # At 5 and 10 ms refractory periods a 50 ms window admits at most
            # ten spikes per core cell and five per motor cell.
            if count(core) > 10 * cfg["cells"] or not (
                len(action(choice, layout)) <= count(motor) <= 5 * len(layout)
            ):
                raise ValueError("impossible spike or channel count")
            values = map(count, (core, motor, int(bool(choice)), formed, removed))
            counts.update(dict(zip(COUNTS, values, strict=True)))
        panel = run["panel"]
        points[end] = {
            "through": dict(counts),
            "state": state(panel, layout, d),
            **{name: responses(panel, keys, name) for name in IMAGES},
        }
        previous = windows[-1][2]
        start = end
    return {"points": points, "bytes": dict(sizes)}


def summarize(points):
    def med(rows):
        return {k: median(p[k] for p in rows) for k in rows[0]}

    out = {k: med([p[k] for p in points]) for k in ("through", "state")}
    for label in IMAGES:
        rows = [p[label] for p in points]
        out[label] = {k: med([p[k] for p in rows]) for k in LABELS}
        for a, b in (("g35", "g50"), ("g50", "fixed"), ("release", "fixed")):
            key = a + "_vs_" + b
            gains = [p[key]["gain"] for p in rows]
            out[label][key] = {
                "gains": gains,
                "wins_ties_losses": [
                    sum((n > 0) - (n < 0) == s for n in gains) for s in [1, 0, -1]
                ],
                "different_outputs": sum(p[key]["keys"] for p in rows),
                "different_counts": sum(p[key]["vectors"] for p in rows),
                "saturated_both": sum(
                    p[a]["outputs"] == p[b]["outputs"] == study.LOOK for p in rows
                ),
                "silent_both": sum(p[a]["outputs"] == p[b]["outputs"] == 0 for p in rows),
            }
    return out


def audit(rows):
    if not rows:
        raise ValueError("empty archive")
    common = rows[0]["origins"]
    if (
        common["framework"] != study.REVISION
        or common["vga"] != study.SCREEN_SHA256
        or common["dark"] != sha256(b"P6\n640 400\n255\n" + bytes(640 * 400 * 3)).hexdigest()
    ):
        raise ValueError("different frame or framework")
    for field in ("observer", "probe"):
        fingerprint(common[field])
    groups = {}
    for case, row in zip(study.CASES, rows, strict=True):
        if (
            common != row["origins"]
            or len(row["checkpoints"]) != len(study.STOPS)
            or row["checkpoints"][0]["keys"] != rows[0]["checkpoints"][0]["keys"]
        ):
            raise ValueError("mixed provenance, incomplete history or different keyboard")
        seed, r, d = case
        name = f"{r}_{'distributed' if d else 'local'}"
        groups.setdefault(name, {})[seed] = line(case, row)
    summary = {}
    for name, group in groups.items():
        scale = 30 * 24 * 3600 * 20 / study.STOPS[-1] / 10**9
        gigs = {}
        for codec in SIZES:
            values = [q["bytes"][codec] * scale for q in group.values()]
            gigs[codec] = [min(values), median(values), max(values)]
        summary[name] = {
            "gb_per_30_model_days": gigs,
            **{str(k): summarize([q["points"][k] for q in group.values()]) for k in study.STOPS},
        }
    return {"origins": common, "summary": summary, "starts": groups}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, nargs="?", default=study.RESULT)
    parser.add_argument("--starts", action="store_true")
    args = parser.parse_args()
    data = audit(read(args.archive))
    print(json.dumps(data if args.starts else data["summary"], indent=2, allow_nan=False))
