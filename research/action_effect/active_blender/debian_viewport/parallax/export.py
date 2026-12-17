"""Measure geometry independently of the unmodified whole-frame sensor pipelines."""

import argparse
from itertools import product
from pathlib import Path

import numpy as np

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture as c
from .. import verify as optics


def sources():
    files = (Path(__file__), Path(optics.__file__), Path(optics.optics.__file__),
             Path(c.viewport.display.prior.__file__), Path(c.viewport.display.lab.room.__file__))
    return {str(p.relative_to(c.viewport.LAB)): fingerprint(p) for p in files}


def receipts(sessions):
    require(tuple((s["scene"], s["condition"]) for s in sessions) == c.CASES, "unexpected study population")
    for session in sessions:
        require(session["readonly"] == [True, True] and session["error"] is None, "unsafe or incomplete guest")
        position, before = 0, session["camera_positions"]["0"]
        first = {"0": before}
        observed = []
        for step, (key, row) in enumerate(zip(c.physical.schedule("left"), session["rows"], strict=True), 1):
            require(row["step"] == step and row["key"] == key and row["before"] == before and
                    row["before_pose"] == position and row["display_us"] > 0, "discontinuous visual history")
            c.physical.action.check_receipt(position, key, row["after_pose"], row["reports"], row["event"])
            if key != "wait":
                observed.append((position, key))
            position, before = row["after_pose"], row["after"]
            first.setdefault(str(position), before)
        require(first == session["camera_positions"] and position == 0 and
                sorted(observed) == list(product(range(-2, 3), ("left", "right"))), "incomplete circuit")


def panels(rgb):
    image = np.frombuffer(rgb, dtype=np.uint8).reshape((800, 1280, 3))
    red, green, blue = image[140:600, 140:920].astype(np.int16).transpose(2, 0, 1)
    masks = ((blue > red + 30) & (green > red + 20), (red > blue + 50) & (red > green + 20))
    result = {}
    for color, mask, signal in zip(("cyan", "amber"), masks, (blue, red), strict=True):
        y, x = np.nonzero(mask)
        histogram = np.bincount(signal[mask], minlength=256)
        peaks = sorted(range(256), key=histogram.__getitem__, reverse=True)[:2]
        result[color] = {"x": round(140 + float(x.mean()), 8), "y": round(140 + float(y.mean()), 8),
                         "width": int(np.ptp(x) + 1), "height": int(np.ptp(y) + 1), "size": len(x),
                         "levels": [[i, int(histogram[i])] for i in peaks]}
    return result


def encode(root, assets, binary):
    info = runner.load(root / "sources.json")
    require(info == c.metadata(assets, root / "scenes"), "changed guest inputs or sensor")
    require(fingerprint(binary) == optics.prior.SENSOR, "changed fine retina")
    folders = [root / f"{scene}-{condition}" for scene, condition in c.CASES]
    sessions = [runner.load(p / "completed.json.gz") for p in folders]
    receipts(sessions)
    fine, pixels = optics.export_frames(folders, sessions, binary)
    coarse, phasic, regions = {}, {}, {}
    for folder, lap in zip(folders, sessions, strict=True):
        frames = folder / "frames"
        observed = c.viewport.display.prior.sensors(frames, lap["rows"])
        for digest, code in observed["tonic"].items():
            require(coarse.setdefault(digest, code) == code, "different output for identical input")
            geometry = panels(c.viewport.display.lab.room.desktop.read_rgb(frames, digest))
            require(regions.setdefault(digest, geometry) == geometry, "changed geometry")
        for effect in observed["effects"]:
            pair = tuple(effect["pair"])
            require(phasic.setdefault(pair, effect) == effect, "different difference pulses for identical images")
    return info | {"encoding": sources(), "fine": optics.prior.SENSOR, "sessions": sessions, "pixels": pixels,
                   "panels": regions, "stimuli": fine, "coarse": coarse, "phasic": list(phasic.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    for name in ("private", "assets", "sensor"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--archive", type=Path, default=c.ARCHIVE)
    args = parser.parse_args()
    measured = encode(args.private.resolve(), args.assets.resolve(), args.sensor.resolve())
    if args.command == "record":
        require(not args.archive.exists(), "preserve prior observations")
        args.archive.parent.mkdir(exist_ok=True)
        runner.save(args.archive, measured)
    require(runner.load(args.archive) == measured, "different physical replay")
    print("verified", len(measured["sessions"]), "guests", len(measured["coarse"]), "images",
          len(measured["phasic"]), "pairs")
