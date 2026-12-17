"""Preserve all physical impulses and select only the registered contiguous triplets."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture as c
from .. import export as optics


def receipts(sessions):
    require(tuple((s["family"], s["scene"]) for s in sessions) == c.CASES, "unexpected physical sessions")
    triples = []
    for lap in sessions:
        require(lap["condition"] == "translation" and lap["readonly"] == [True, True] and lap["error"] is None,
                "unsafe or incomplete guest")
        pose, before = 0, lap["camera_positions"]["0"]
        first, elapsed = {"0": before}, 0
        for n, (key, row) in enumerate(zip(c.schedule(), lap["rows"], strict=True), 1):
            target = c.endpoint(pose, key)
            event = None if key == "wait" else {"event": key.upper() + "_ARROW", "pose": target}
            require(row["key"] == key and row["step"] == n and row["before"] == before and
                    row["before_pose"] == pose and row["after_pose"] == target and row["event"] == event and
                    row["reports"] == ([] if key == "wait" else [[key], []]) and
                    0 < row["display_us"] <= row["elapsed_us"] - elapsed + 1, "invalid timed hardware receipt")
            pose, before, elapsed = target, row["after"], row["elapsed_us"]
            first.setdefault(str(pose), before)
        require(first == lap["camera_positions"] and pose == 0, "discontinuous physical history")
        offset = 0
        for i, j, sign in c.BLOCKS:
            for start, kind, expected in ((2, "inner", (-i*sign, 0, j*sign)),
                                          (3, "outer", (0, j*sign, (i+j)*sign))):
                a, b = lap["rows"][offset+start:offset+start+2]
                require((a["before_pose"], a["after_pose"], b["after_pose"]) == expected and
                        a["after"] == b["before"], "invalid motion triple")
                triples.append({"family": lap["family"], "scene": lap["scene"], "kind": kind,
                                "direction": "right" if sign == 1 else "left",
                                "key1": a["key"], "key2": b["key"],
                                "port1": c.PORTS.index(a["key"]), "port2": c.PORTS.index(b["key"]),
                                "steps": [a["step"], b["step"]], "a": a["before"], "b": a["after"], "c": b["after"]})
            offset += 9 if i == j == 3 else 7
        require(offset == len(lap["rows"]), "unused episode tail")
    return triples


def encode(root, assets, binary):
    info = runner.load(root / "sources.json")
    require(info == c.metadata(assets, root / "scenes"), "changed guest or study inputs")
    require(fingerprint(binary) == optics.optics.prior.SENSOR, "changed fine sensor")
    folders = [root / f"{family}-{scene}" for family, scene in c.CASES]
    sessions = [runner.load(p / "completed.json.gz") for p in folders]
    triples = receipts(sessions)
    fine, measured = optics.optics.export_frames(folders, sessions, binary)
    coarse, phasic, regions = {}, {}, {}
    with ThreadPoolExecutor(max_workers=2) as workers:
        jobs = [workers.submit(c.base.viewport.display.prior.sensors, p / "frames", lap["rows"])
                for p, lap in zip(folders, sessions, strict=True)]
        for folder, job in zip(folders, jobs, strict=True):
            observed = job.result()
            for digest, code in observed["tonic"].items():
                require(coarse.setdefault(digest, code) == code, "different output for identical input")
                rgb = c.base.viewport.display.lab.room.desktop.read_rgb(folder / "frames", digest)
                geometry = optics.panels(rgb)
                require(regions.setdefault(digest, geometry) == geometry, "different geometry")
            for effect in observed["effects"]:
                pair = tuple(effect["pair"])
                require(phasic.setdefault(pair, effect) == effect, "different response for identical images")
    return info | {"encoding": optics.sources(), "export": fingerprint(Path(__file__)),
                   "fine": optics.optics.prior.SENSOR, "sessions": sessions, "triples": triples,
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
