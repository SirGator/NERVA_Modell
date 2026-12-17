"""Extract and independently replay complete measured streams from private RGB."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture as c

optics = c.optics


def split(session):
    return session | {"rows": [r for r in session["rows"] if r["key"] != "wait"],
                      "waits": [r for r in session["rows"] if r["key"] == "wait"]}


def history(session):
    require(session["readonly"] == [True, True] and session["error"] is None, "unfinished or unsafe guest")
    require(len(session["rows"]) == 100 and len(session["waits"]) == 25 and
            all(r["key"] == "wait" for r in session["waits"]), "invalid action categories")
    return sorted(session["rows"] + session["waits"], key=lambda r: r["step"])


def audit(session):
    rows = history(session)
    pose, before = c.CENTER, rows[0]["before"]
    first = {pose: before}
    observed = set()
    for step, (expected, row) in enumerate(zip(c.route(session["order"]), rows, strict=True), 1):
        key = row["key"]
        require(expected == key and row["step"] == step and before == row["before"] and
                row["before_pose"] == list(pose) and row["display_us"] > 0, "discontinuous visual history")
        observed.add((pose, key))
        target = row["after_pose"]
        c.plane.receipt(list(pose), key, target, row["reports"], row["event"])
        pose, before = tuple(target), row["after"]
        first.setdefault(pose, before)
    require(pose == c.CENTER and observed == set(product(c.POSES, (*c.KEYS, "wait"))),
            "missing or duplicated measured step")
    return first


def encode_session(folder, session, binary):
    first = audit(session)
    rows = history(session)
    journal = [json.loads(row) for row in (folder / "journal.jsonl").read_text().splitlines()]
    require(journal == rows and split(runner.load(folder / "completed.json.gz")) == session,
            "changed physical history")
    frames = folder / "frames"
    coarse = c.plane.viewport.display.prior.sensors(frames, rows)
    rgb = {key: optics.ROOM.desktop.read_rgb(frames, key) for key in coarse["tonic"]}
    require(all(sha256(data).hexdigest() == key for key, data in rgb.items()), "raw frame digest mismatch")
    with TemporaryDirectory(prefix="nerva-plane-bank-") as work:
        paths = {d: {"path": Path(work) / f"{d}.rgb"} for d in rgb}
        for digest, data in rgb.items():
            paths[digest]["path"].write_bytes(data)
        fine = optics.optics.encode(binary, paths)
    return coarse, fine, optics.measure(rows, rgb, first)


def encode(root, assets, binary):
    data = runner.load(root / "capture.json.gz")
    info = runner.load(root / "sources.json")
    require(info == c.metadata(assets) and info == {k: v for k, v in data.items() if k != "sessions"},
            "different hardware or study plan")
    require(fingerprint(binary) == optics.known.SENSOR, "changed fine-grid receptor")
    sessions = [split(s) for s in data["sessions"]]
    require(tuple(s["order"] for s in sessions) == c.ORDERS, "changed starts")
    tonic, fine, effects, pixels = {}, {}, {}, []
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(encode_session, root / s["order"], s, binary) for s in sessions]
        for job in jobs:
            coarse, high, measured = job.result()
            pixels.append(measured)
            for src, dst in ((coarse["tonic"], tonic), (high, fine)):
                for key, value in src.items():
                    require(dst.setdefault(key, value) == value, "tonic change on duplicate input")
            for edge in coarse["effects"]:
                require(effects.setdefault(tuple(edge["pair"]), edge) == edge, "effect changed on duplicate input")
    return info | {"sessions": sessions, "pixels": pixels, "coarse": tonic, "stimuli": fine,
                   "phasic": list(effects.values()), "encoding": optics.encoding_sources(),
                   "fine": optics.known.SENSOR, "export": fingerprint(Path(__file__))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    for name in ("private", "assets", "sensor"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--archive", type=Path, default=c.ARCHIVE)
    args = parser.parse_args()
    measured = encode(args.private, args.assets, args.sensor)
    if args.command == "record":
        require(not args.archive.exists(), "preserve existing results")
        args.archive.parent.mkdir(exist_ok=True)
        runner.save(args.archive, measured)
    require(runner.load(args.archive) == measured, "changed physical replay")
    print("verified", len(measured["sessions"]), "guests", len(measured["coarse"]), "full RGB images",
          len(measured["phasic"]), "distinct ordered pairs")
