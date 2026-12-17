"""Re-encode every observed RGB pair without feeding any result to the guest."""

import argparse
from itertools import product
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture
from .. import verify as optics

RESULTS = capture.HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"


def sources():
    files = [Path(__file__), Path(optics.__file__), Path(optics.motion.__file__), Path(optics.optics.__file__)]
    return {str(p.relative_to(capture.viewport.LAB)): fingerprint(p) for p in files}


def receipts(sessions):
    require(tuple((s["scene"], s["first"]) for s in sessions) == capture.CASES, "changed study population")
    for session in sessions:
        require(session["error"] is None and session["readonly"] == [True, True], "invalid guest completion")
        position, before = 0, session["camera_positions"]["0"]
        positions, coverage = {"0": before}, []
        for step, (key, r) in enumerate(zip(capture.schedule(session["first"]), session["rows"], strict=True), 1):
            require(r["step"] == step and r["key"] == key and r["before_pose"] == position and
                    r["before"] == before and r["display_us"] > 0, "discontinuous visual history")
            capture.action.check_receipt(position, key, r["after_pose"], r["reports"], r["event"])
            if key != "wait":
                coverage.append((position, key))
            position, before = r["after_pose"], r["after"]
            positions.setdefault(str(position), before)
        require(positions == session["camera_positions"] and position == 0 and
                sorted(coverage) == list(product(range(-2, 3), capture.ORDERS)), "missing physical pair")


def encode(root, assets, binary):
    info = runner.load(root / "sources.json")
    require(info == capture.metadata(assets, root / "scenes"), "changed guest inputs or sensor")
    require(fingerprint(binary) == optics.prior.SENSOR, "different fine retina build")
    folders = [root / f"{scene}-{first}" for scene, first in capture.CASES]
    sessions = [runner.load(p / "completed.json.gz") for p in folders]
    receipts(sessions)
    stimuli, pixels = optics.export_frames(folders, sessions, binary)
    coarse, phasic = {}, {}
    for folder, lap in zip(folders, sessions, strict=True):
        observed = capture.viewport.display.prior.sensors(folder / "frames", lap["rows"])
        for digest, code in observed["tonic"].items():
            require(coarse.setdefault(digest, code) == code, "tonic change on duplicate input")
        for effect in observed["effects"]:
            pair = tuple(effect["pair"])
            require(phasic.setdefault(pair, effect) == effect, "phasic change on duplicate input")
    return info | {"encoding": sources(), "fine": optics.prior.SENSOR, "motion": optics.motion.HOST,
                   "sessions": sessions, "pixels": pixels, "stimuli": stimuli, "coarse": coarse,
                   "phasic": list(phasic.values())}


def run(bundle, motion):
    require(fingerprint(motion) == optics.motion.HOST, "different motion build")
    return optics.experiments(bundle["sessions"], bundle["stimuli"], motion)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--private", type=Path)
    parser.add_argument("--sensor", type=Path)
    parser.add_argument("--motion", type=Path)
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    require(bool(args.private) == bool(args.sensor) == bool(args.assets), "incomplete physical paths")
    if args.command == "record":
        require(not args.archive.exists() and args.private and args.motion, "use a fresh output and pinned builds")
        data = encode(args.private, args.assets, args.sensor)
        trials = run(data, args.motion)
        args.archive.parent.mkdir(exist_ok=True)
        runner.save(args.archive, data | {"trials": trials})
    bundle = runner.load(args.archive)
    receipts(bundle["sessions"])
    require(bundle["sources"] == capture.sources() and bundle["encoding"] == sources(), "changed measurement path")
    if args.private:
        require(encode(args.private, args.assets, args.sensor) == {k: v for k, v in bundle.items() if k != "trials"},
                "physical encoding changed")
    if args.motion:
        require(run(bundle, args.motion) == bundle["trials"], "local motion replay changed")
    print("verified", len(bundle["sessions"]), "sessions", len(bundle["stimuli"]), "distinct RGB",
          len(bundle["phasic"]), "distinct ordered pairs")
