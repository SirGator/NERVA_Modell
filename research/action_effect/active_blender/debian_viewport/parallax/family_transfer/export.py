"""Export four prespecified contiguous crossings per hidden geometry."""

import argparse
from itertools import product
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture as c
from .. import export as optics

# First step of each pair, in the unbroken four-key runs across the center.
TRIPLES = (("inner", "right", 7), ("outer", "right", 8),
           ("inner", "left", 13), ("outer", "left", 14))


def triples(sessions):
    require(tuple((s["scene"], s["condition"]) for s in sessions) == c.CASES, "changed guest pair")
    result = []
    for lap in sessions:
        require(lap["readonly"] == [True, True] and lap["error"] is None, "unsafe or incomplete guest")
        pose, before = 0, lap["camera_positions"]["0"]
        first, observed = {"0": before}, set()
        for index, (key, row) in enumerate(zip(c.ACTIONS, lap["rows"], strict=True), 1):
            require(row["step"] == index and row["key"] == key and row["before"] == before and
                    row["before_pose"] == pose and row["display_us"] > 0, "discontinuous measurement")
            c.base.physical.action.check_receipt(pose, key, row["after_pose"], row["reports"], row["event"])
            if key != "wait":
                observed.add((pose, key))
            pose, before = row["after_pose"], row["after"]
            first.setdefault(str(pose), before)
        require(first == lap["camera_positions"] and pose == 0 and
                observed == set(product(range(-2, 3), ("left", "right"))), "missing directed observation")
        for family, key, i in TRIPLES:
            a, b = lap["rows"][i - 1:i + 1]
            sign = 1 if key == "right" else -1
            poses = (-sign, 0, sign) if family == "inner" else (0, sign, 2 * sign)
            require((a["before_pose"], a["after_pose"], b["after_pose"]) == poses and
                    a["key"] == b["key"] == key and a["after"] == b["before"], "broken physical triplet")
            result.append({"scene": lap["scene"], "kind": family, "key": key, "steps": [i, i + 1],
                           "a": a["before"], "b": a["after"], "c": b["after"]})
    return result


def encode(root, assets, binary):
    info = runner.load(root / "sources.json")
    require(info == c.metadata(assets, root / "scenes"), "changed guest or scene")
    require(fingerprint(binary) == optics.optics.prior.SENSOR, "changed 32×20 sensor")
    folders = [root / f"{scene}-{condition}" for scene, condition in c.CASES]
    sessions = [runner.load(p / "completed.json.gz") for p in folders]
    sequences = triples(sessions)
    fine, measured = optics.optics.export_frames(folders, sessions, binary)
    coarse, phasic, regions = {}, {}, {}
    for folder, lap in zip(folders, sessions, strict=True):
        frames = folder / "frames"
        observed = c.base.viewport.display.prior.sensors(frames, lap["rows"])
        for digest, code in observed["tonic"].items():
            require(coarse.setdefault(digest, code) == code, "different output for identical input")
            geometry = optics.panels(c.base.viewport.display.lab.room.desktop.read_rgb(frames, digest))
            require(regions.setdefault(digest, geometry) == geometry, "different geometry")
        for effect in observed["effects"]:
            pair = tuple(effect["pair"])
            require(phasic.setdefault(pair, effect) == effect, "different effect for duplicate images")
    return info | {"encoding": optics.sources(), "export": fingerprint(Path(__file__)),
                   "fine": optics.optics.prior.SENSOR, "sessions": sessions, "triples": sequences,
                   "pixels": measured, "panels": regions, "stimuli": fine, "coarse": coarse,
                   "phasic": list(phasic.values())}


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
          len(measured["phasic"]), "pairs", len(measured["triples"]), "triples")
