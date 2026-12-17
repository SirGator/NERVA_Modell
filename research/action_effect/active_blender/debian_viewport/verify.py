"""Verify live Blender camera recordings and replay the unchanged motion graph."""

import argparse
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

import numpy as np

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import capture
from ..debian_choice.retina32 import export as prior
from ..debian_choice.retina32 import motion
from ..local_motion import export as optics


RESULT = capture.HERE / "results" / "viewport.json.gz"
MODES = ("intact", "permuted_after", "cut_before", "cut_after", "delayed_after")


def receipts(data):
    position = 0
    known = {0: data["camera_positions"]["0"]}
    previous = known[0]
    for step, (key, row) in enumerate(zip(capture.display.ACTIONS, data["rows"], strict=True), 1):
        target = max(-2, min(2, position + {"left": -1, "right": 1, "wait": 0}[key]))
        event = None if key == "wait" else {"event": key.upper() + "_ARROW", "pose": target}
        require(row["step"] == step and row["key"] == key and row["event"] == event and
                row["reports"] == ([] if key == "wait" else [[key], []]) and row["before"] == previous and
                row["before_pose"] == position and row["after_pose"] == target, "invalid physical receipt")
        previous = row["after"]
        require(row["repeat_exact"] == (known.setdefault(target, previous) == previous) and
                row["effect_exact"] == ((position != target) == (row["before"] != previous)),
                "inconsistent viewport criterion")
        position = target
    require(data["camera_positions"] == {str(key): value for key, value in known.items()}, "wrong positions")
    expected = len(set(known.values())) == 5 and all(
        row["repeat_exact"] and row["effect_exact"] for row in data["rows"])
    require(data["pixel_gate"] == expected, "wrong optical criterion")


def export_frames(folders, sessions, binary):
    hashes = set()
    measurements = []
    with TemporaryDirectory(prefix="nerva-viewport-retina-") as stage:
        frames = {}
        for folder, lap in zip(folders, sessions, strict=True):
            journal = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
            require(journal == lap["rows"], "physical journal changed")
            for digest in {row[field] for row in journal for field in ("before", "after")}:
                raw = capture.display.lab.room.desktop.read_rgb(folder / "frames", digest)
                path = Path(stage) / f"{digest}.rgb"
                if digest not in hashes:
                    path.write_bytes(raw)
                require(path.read_bytes() == raw and fingerprint(path) == digest, "changed physical pixels")
                hashes.add(digest)
                frames[digest] = {"path": path}
            measurements.append(measure_pixels(lap, frames))
        return optics.encode(binary, frames), measurements


def measure_pixels(lap, frames):
    used = {row[field] for row in lap["rows"] for field in ("before", "after")}
    originals = {digest: np.frombuffer(frames[digest]["path"].read_bytes(), dtype=np.uint8)
                 .reshape(800, 1280, 3).astype(np.int16) for digest in used}
    centers = {}
    for digest, image in originals.items():
        red, green, blue = image[140:600, 140:920].transpose(2, 0, 1)
        regions = ((blue > red + 30) & (green > red + 20), (red > blue + 50) & (red > green + 20))
        require(all(mask.sum() > 2000 for mask in regions), "lost visible objects in viewport")
        centers[digest] = [float(mask.nonzero()[1].mean()) + 140 for mask in regions]
    records = []
    for row in lap["rows"]:
        before, after = row["before"], row["after"]
        reference = lap["camera_positions"][str(row["after_pose"])]
        transition = np.abs(originals[before] - originals[after])
        repeated = np.abs(originals[reference] - originals[after])
        records.append({"step": row["step"], "changed_pixels": int(np.any(transition, axis=2).sum()),
                        "max_channel_step": int(transition.max()),
                        "different_pixels_from_first_view": int(np.any(repeated, axis=2).sum()),
                        "max_channel_from_first_view": int(repeated.max()),
                        "marker_dx_px": [round(y - x, 5) for x, y in
                                         zip(centers[before], centers[after], strict=True)]})
    return records


def experiments(sessions, inputs, binary):
    results = []
    rows = [row for lap in sessions for row in lap["rows"]]
    pairs = [{"before": inputs[row["before"]], "after": inputs[row["after"]]} for row in rows]
    for mode in MODES:
        request = json.dumps({"mode": mode, "pairs": pairs}) + "\n"
        process = run([binary], input=request, capture_output=True, text=True, timeout=100, check=True)
        reply = json.loads(process.stdout)
        require(reply["cells"] == 59_281 and reply["contacts"] == 88_560, "changed native circuit")
        require(len(reply["trials"]) == len(pairs), "incomplete native replay")
        results.append(reply["trials"])
    return {mode: rows for mode, rows in zip(MODES, results, strict=True)}


def evaluate(bundle):
    sessions = bundle["sessions"]
    for lap in sessions:
        receipts(lap)
    rows = [row for lap in sessions for row in lap["rows"]]
    pixels = [row for lap in bundle["pixels"] for row in lap]
    require(len(pixels) == len(rows) and all(
        (pixel["step"] == row["step"] and
         (pixel["changed_pixels"] == 0) == (row["before"] == row["after"]) and
         (pixel["different_pixels_from_first_view"] == 0) == row["repeat_exact"])
        for pixel, row in zip(pixels, rows, strict=True)), "pixel measurements disagree with journals")
    trials = bundle["trials"]
    direction = [row["before_pose"] - row["after_pose"] for row in rows]
    require(set(trials) == set(MODES) and all(len(variants) == len(rows) for variants in trials.values()),
            "incomplete study")
    result = {"pixel_gate": [lap["pixel_gate"] for lap in sessions], "keys": sum(bool(row["event"]) for row in rows),
              "independent_pixel_replay": sessions[0] == sessions[1], "moving": sum(sign != 0 for sign in direction),
              "stationary": sum(sign == 0 for sign in direction)}
    for mode, events in trials.items():
        features = [motion.events(answer, bundle["stimuli"][row["before"]], bundle["stimuli"][row["after"]])
                    for row, answer in zip(rows, events, strict=True)]
        paired = list(zip(direction, features, strict=True))
        result[mode] = {"correct_direction": sum(sign != 0 and motion.direction(answer) == sign
                                                 for sign, answer in paired),
                        "silent_when_static": sum(sign == 0 and not answer for sign, answer in paired)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--sensor", type=Path)
    parser.add_argument("--motion", type=Path)
    parser.add_argument("--private", type=Path, nargs=2)
    args = parser.parse_args()
    require(bool(args.private) == bool(args.sensor), "private pixel replay requires a receptor build")
    if args.sensor:
        require(fingerprint(args.sensor) == prior.SENSOR, "different receptor executable")
        sessions = [json.loads((folder / "complete.json").read_text()) for folder in args.private]
        stimuli, measured = export_frames(args.private, sessions, args.sensor)
    if args.motion:
        require(fingerprint(args.motion) == motion.HOST, "different motion executable")
    if args.command == "record":
        require(args.sensor and args.motion and not RESULT.exists(), "record a fresh complete examination")
        artifact = {"sessions": sessions, "stimuli": stimuli, "pixels": measured,
                    "trials": experiments(sessions, stimuli, args.motion)}
        artifact["summary"] = evaluate(artifact)
        RESULT.parent.mkdir(exist_ok=True)
        runner.save(RESULT, artifact)
    bundle = runner.load(RESULT)
    summary = evaluate(bundle)
    require(summary == bundle["summary"], "changed public evaluation")
    if args.private:
        require(sessions == bundle["sessions"] and stimuli == bundle["stimuli"] and measured == bundle["pixels"],
                "changed guest capture")
    if args.motion:
        require(experiments(bundle["sessions"], bundle["stimuli"], args.motion) == bundle["trials"],
                "changed native motion response")
    print(summary)


if __name__ == "__main__":
    main()
