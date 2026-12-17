"""Verify physical two-axis receipts and replay the unchanged native receptors."""

import argparse
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture
from ...debian_choice.retina32 import export as known
from ...local_motion import export as optics


RESULTS = capture.HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SUMMARY = RESULTS / "summary.json"
ROOM = capture.viewport.display.lab.room
MARKERS = ("cyan", "amber")


def audit(rows):
    position, previous = [0, 0], rows[0]["before"]
    first = {tuple(position): previous}
    for step, (key, row) in enumerate(zip(capture.schedule(), rows, strict=True), 1):
        require(row["step"] == step and row["key"] == key and row["before_pose"] == position
                and row["before"] == previous and row["display_us"] > 0, "discontinuous visual history")
        target = row["after_pose"]
        capture.receipt(position, key, target, row["reports"], row["event"])
        previous, position = row["after"], target
        first.setdefault(tuple(position), previous)
    require(set(first) == set(product(range(-2, 3), repeat=2)) and position == [0, 0],
            "incomplete camera plane")
    return first


def centers(image):
    red, green, blue = image[140:600, 140:920].astype(np.int16).transpose(2, 0, 1)
    regions = ((blue > red + 30) & (green > red + 20), (red > blue + 50) & (red > green + 20))
    require(all(mask.sum() > 2000 for mask in regions), "lost a visible marker in the viewport")
    result = {}
    for name, mask in zip(MARKERS, regions, strict=True):
        y, x = mask.nonzero()
        result[name] = (float(x.mean()) + 140, float(y.mean()) + 140)
    return result


def pixels(before, after):
    delta = np.abs(before.astype(np.int16) - after)
    return int(np.any(delta, axis=2).sum()), int(delta.max())


def measure(rows, rgb, first):
    frames = {d: np.frombuffer(data, dtype=np.uint8).reshape((800, 1280, 3)) for d, data in rgb.items()}
    markers = {d: centers(frame) for d, frame in frames.items()}
    measured = []
    for row in rows:
        before, after = row["before"], row["after"]
        initial = first[tuple(row["after_pose"])]
        changed, peak = pixels(frames[before], frames[after])
        repeated, repeat_peak = pixels(frames[initial], frames[after])
        displacement = {}
        for marker in MARKERS:
            displacement[marker] = [
                round(last - start, 5)
                for start, last in zip(markers[before][marker], markers[after][marker], strict=True)
            ]
        measured.append({"step": row["step"], "changed_pixels": changed, "max_channel": peak,
                         "repeat_pixels": repeated, "repeat_channel": repeat_peak, "marker_xy_px": displacement})
    return measured


def optics_match(row, marker_xy):
    x, y = (b - a for a, b in zip(row["before_pose"], row["after_pose"], strict=True))
    if not (x or y):
        return all(max(abs(u), abs(v)) < 1 for u, v in marker_xy.values())
    if x:
        return all(-x * u >= 10 and abs(v) < 2 for u, v in marker_xy.values())
    return all(y * v >= 10 and abs(u) < 2 for u, v in marker_xy.values())


def encoding_sources():
    files = (Path(__file__), Path(optics.__file__), Path(ROOM.__file__),
             capture.viewport.LAB / "examples/baby1_sensor.rs")
    return {str(p.relative_to(capture.viewport.LAB)): fingerprint(p) for p in files}


def encode(folder, assets, binary):
    record = runner.load(folder / "capture.json.gz")
    require(record["readonly"] == [True, True] and runner.load(folder / "sources.json") == capture.metadata(assets),
            "physical capture sources changed")
    require(all(record[key] == value for key, value in capture.metadata(assets).items()),
            "private capture does not match the capture manifest")
    require(fingerprint(binary) == known.SENSOR, "changed fine-grid native receptor")
    rows = record["rows"]
    journal = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
    require(rows == journal, "physical journal changed")
    first = audit(rows)
    pairs = sorted({(row["before"], row["after"]) for row in rows})
    rgb = {digest: ROOM.desktop.read_rgb(folder / "frames", digest) for digest in sorted(set().union(*pairs))}
    with TemporaryDirectory(prefix="nerva-plane-retina-") as work:
        paths = {d: {"path": Path(work) / f"{d}.rgb"} for d in rgb}
        for digest, data in rgb.items():
            path = paths[digest]["path"]
            path.write_bytes(data)
            require(fingerprint(path) == digest, "raw capture hash changed")
        tonic = optics.encode(binary, paths)
    phasic = [{"pair": [a, b], **ROOM.feedback(rgb[a], rgb[b])} for a, b in pairs]
    return record | {"encoding": encoding_sources(), "retina32_sha256": known.SENSOR,
                     "measurements": measure(rows, rgb, first), "tonic": tonic, "phasic": phasic}


def packets(events, fields):
    pairs = [tuple(event) for event in events]
    require(pairs == sorted(set(pairs)) and all(
        1 <= time <= 3000 and 0 <= addr < 6 * fields for time, addr in pairs), "invalid native pulses")


def summarize(bundle):
    require(bundle["readonly"] == [True, True] and bundle["sources"] == capture.sources()
            and bundle["encoding"] == encoding_sources() and bundle["retina32_sha256"] == known.SENSOR,
            "changed capture contract")
    rows = bundle["rows"]
    first = audit(rows)
    effects = {tuple(r["pair"]): r for r in bundle["phasic"]}
    pairs = {(r["before"], r["after"]) for r in rows}
    require(set(effects) == pairs and len(effects) == len(bundle["phasic"]), "incomplete paired effects")
    tonic = bundle["tonic"]
    require(set(tonic) == set().union(*pairs), "incomplete tonic frames")
    for digest, events in tonic.items():
        require(len(bytes.fromhex(digest)) == 32, "invalid image hash")
        packets(events, 640)
    moving, stationary = [], []
    for row, obs in zip(rows, bundle["measurements"], strict=True):
        pose_changed = row["before_pose"] != row["after_pose"]
        effect = effects[row["before"], row["after"]]
        for name in ("pulse", "old"):
            packets(effect[name], 64)
        require(row["step"] == obs["step"] and effect["pixels"] == obs["changed_pixels"]
                and (obs["changed_pixels"] == 0) == (row["before"] == row["after"])
                and (obs["repeat_pixels"] == 0) == (first[tuple(row["after_pose"])] == row["after"]),
                "pixel measurements disagree with capture")
        record = {"key": row["key"], "optical": optics_match(row, obs["marker_xy_px"]),
                  "pulse_present": bool(effect["pulse"]), "axis_shifts": obs["marker_xy_px"]}
        (moving if pose_changed else stationary).append(record)
    require((len(moving), len(stationary), sum(r["key"] == "wait" for r in stationary)) == (40, 8, 4),
            "incorrect registered denominators")
    moves_by_key = {}
    for key in ("left", "right", "up", "down"):
        subset = [r for r in moving if r["key"] == key]
        axis = int(key in ("up", "down"))
        ranges = {}
        for marker in MARKERS:
            values = [abs(r["axis_shifts"][marker][axis]) for r in subset]
            ranges[marker] = [min(values), max(values)]
        moves_by_key[key] = {"moves": len(subset), "matches": sum(r["optical"] for r in subset),
                             "abs_shift_px": ranges}
    supports = {tuple(sorted({a for _, a in tonic[d]})) for d in first.values()}
    return {"poses": len(first), "first_rgb": len(set(first.values())), "first_tonic32_supports": len(supports),
            "distinct_rgb": len(tonic), "ordered_pairs": len(effects), "steps": len(rows),
            "confirmed_keys": sum(r["event"] is not None for r in rows), "moves": len(moving),
            "moves_by_key": moves_by_key, "bounds": 4, "holds": 4,
            "moving_optical_matches": sum(r["optical"] for r in moving),
            "stationary_optical_matches": sum(r["optical"] for r in stationary),
            "moving_phasic": sum(r["pulse_present"] for r in moving),
            "stationary_phasic": sum(r["pulse_present"] for r in stationary),
            "max_repeat_pixels": max(r["repeat_pixels"] for r in bundle["measurements"]),
            "max_repeat_channel": max(r["repeat_channel"] for r in bundle["measurements"]),
            "display_us": [min(r["display_us"] for r in rows), max(r["display_us"] for r in rows)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    parser.add_argument("--private", type=Path)
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--sensor", type=Path)
    args = parser.parse_args()
    require(bool(args.private) == bool(args.sensor) == bool(args.assets), "incomplete physical paths")
    if args.command == "write":
        require(args.private and not ARCHIVE.exists() and not SUMMARY.exists(), "preserve existing results")
        data = encode(args.private.resolve(), args.assets.resolve(), args.sensor.resolve())
        summary = summarize(data)
        RESULTS.mkdir(exist_ok=True)
        runner.save(ARCHIVE, data)
        runner.save(SUMMARY, summary)
    data = runner.load(ARCHIVE)
    summary = summarize(data)
    require(SUMMARY.read_bytes() == runner.encode(summary), "changed hardware summary")
    if args.command == "verify" and args.private:
        require(data == encode(args.private.resolve(), args.assets.resolve(), args.sensor.resolve()),
                "native replay changed")
    print(summary)


if __name__ == "__main__":
    main()
