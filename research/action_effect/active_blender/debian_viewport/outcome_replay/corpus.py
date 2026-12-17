"""Verify native 8x8 retinal observations at every measured camera edge."""

import argparse
import json
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import verify as viewport
from ...debian_choice import live

HERE = Path(__file__).resolve().parent
RESULT = HERE / "results" / "pilot.json.gz"
PHYSICAL = viewport.RESULT
MOVES = ("left", "right")
POSITIONS = range(-2, 3)


def index(sessions, coarse, differences, family):
    effects = {tuple(row["pair"]): row["pulse"] for row in differences}
    steps = {}
    for session in sessions:
        for row in session["rows"]:
            key = row["key"]
            if key not in MOVES:
                continue
            pose = row["before_pose"]
            motor = MOVES.index(key)
            target = row["after_pose"]
            pair = row["before"], row["after"]
            require(pose in POSITIONS and target == max(-2, min(2, pose + (-1, 1)[motor])), "unexpected camera edge")
            require(row["event"] == {"event": key.upper() + "_ARROW", "pose": target}
                    and row["reports"] == [[key], []], "missing physical motor witness")
            packet = {"pose": pose, "key": key, "target": target, "before": pair[0], "after": pair[1],
                      "tonic": coarse[pair[0]], "pulse": effects[pair]}
            require(bool(packet["pulse"]) == (pose != target), "optical change disagrees with receptor output")
            samples = steps.setdefault((pose, key), [])
            if packet not in samples:
                samples.append(packet)
    require(set(steps) == {(pose, key) for pose in POSITIONS for key in MOVES}, "missing measured camera edge")
    return {"family": family, "edges": [sample for key in sorted(steps) for sample in steps[key]],
            "recordings": len(sessions), "coarse": coarse}


def pilot(folders):
    bundle = runner.load(PHYSICAL)
    recorded = bundle["sessions"]
    coarse, phasic = {}, {}
    for folder, lap in zip(folders, recorded, strict=True):
        journal = [json.loads(row) for row in (folder / "journal.jsonl").read_text().splitlines()]
        require(journal == lap["rows"], "changed physical viewport session")
        optics = live.display.prior.sensors(folder / "frames", journal)
        for digest, code in optics["tonic"].items():
            require(coarse.setdefault(digest, code) == code, "tonic replay mismatch")
        for edge in optics["effects"]:
            require(phasic.setdefault(tuple(edge["pair"]), edge) == edge, "phasic replay mismatch")
    return index(recorded, coarse, list(phasic.values()), "pilot") | {
        "source": fingerprint(PHYSICAL), "sensor": live.display.metadata()}


def transfer(path):
    observed = runner.load(path)
    sessions = observed["sessions"]
    families = sorted({row["scene"] for row in sessions})
    require(len(families) >= 1, "missing physical transfer sessions")
    return [index([s for s in sessions if s["scene"] == family], observed["coarse"], observed["phasic"], family)
            | {"source": fingerprint(path)} for family in families]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--private", type=Path, nargs=2, required=True)
    args = parser.parse_args()
    data = pilot(args.private)
    if args.command == "record":
        require(not RESULT.exists(), "existing physical corpus")
        RESULT.parent.mkdir(exist_ok=True)
        runner.save(RESULT, data)
    require(runner.load(RESULT) == data, "changed physical stimulus corpus")
    print({"family": data["family"], "recordings": data["recordings"], "edges": len(data["edges"])})


if __name__ == "__main__":
    main()
