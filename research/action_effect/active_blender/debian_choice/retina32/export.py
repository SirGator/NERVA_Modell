"""Passive 32×20 export from the six physical sessions, with an independent sign table."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ...local_motion import export as optics
from .. import live, verify

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
STIMULI = RESULTS / "stimuli.json"
OBSERVER = RESULTS / "observer.json"
SENSOR = "dd16fc8aa05193d8affd4fe963b08bd624d86b7c6c46d514dc1d172fbc2b2db0"
RAW = "452a4b6f00af03005d40164ae6f464382f2b6e8fd80fec0eaffc0378c18b3d36"


def physical():
    require(fingerprint(live.ARCHIVE) == RAW, "previous physical archive changed")
    dataset = runner.load(live.ARCHIVE)
    verify.evaluate(dataset)
    return dataset["sessions"]


def measure(sessions, root, sensor):
    with TemporaryDirectory(prefix="camera-retina-") as work:
        frames = {}
        for lap in sessions:
            folder = root / f"{lap['seed']}-{lap['arm']}"
            raw = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
            require(raw == lap["rows"], "raw journal differs from physical recording")
            for digest in {r[k] for r in raw[live.WARM:] for k in ("before", "after")}:
                rgb = live.ROOM.desktop.read_rgb(folder / "frames", digest)
                path = Path(work) / f"{digest}.rgb"
                if not path.exists():
                    path.write_bytes(rgb)
                require(fingerprint(path) == digest, "inconsistent guest frame")
                frames[digest] = {"path": path}
        require(len(frames) == 5, "incomplete camera series")
        return optics.encode(sensor, frames)


def assemble(sessions, codes):
    original = runner.load(live.display.ARCHIVE)
    ordered = [v["rgb"] for v in original["inputs"]]
    require(set(codes) == set(ordered), "unmatched RGB hashes")
    for pulses in codes.values():
        events = [tuple(e) for e in pulses]
        require(events and events == sorted(set(events)) and
                all(1 <= t <= 3_000 and 0 <= a < 3840 for t, a in events), "invalid signed tonic")
    rows, truth = [], []
    for lap in sessions:
        for record in lap["rows"][live.WARM:]:
            a, b = record["before"], record["after"]
            before, after = ordered.index(a) - 2, ordered.index(b) - 2
            key = record["key"]
            direction = {"left": -1, "right": 1, "wait": 0}[key]
            require(after == min(2, max(-2, before + direction)), "unexpected physical movement")
            index = {"seed": lap["seed"], "arm": lap["arm"], "step": record["step"],
                     "scene": "baseline", "condition": "translation", "pose": before, "key": key,
                     "before_sha256": a, "after_sha256": b, "before_pose": before, "after_pose": after,
                     "split": "retrospective"}
            rows.append({**index, "before": codes[a], "after": codes[b]})
            truth.append({**index, "retinal_direction": before - after,
                          "hardware": None if key == "wait" else record["event"]["hardware"],
                          "blocked": a == b and key != "wait"})
    paths = (Path(__file__), HERE / "PLAN.md", Path(optics.__file__),
             live.display.LAB / "examples/baby1_sensor.rs", live.display.LAB / "sensor_adaptation/receptors.rs")
    sources = {str(p.relative_to(live.display.LAB)): fingerprint(p) for p in paths}
    sources.update(sensor=SENSOR, physical=RAW)
    require(len(rows) == 96, "lost physical choice")
    return ({"sources": sources, "grid": {"width": 32, "height": 20, "channels": 6}, "rows": rows},
            {"sources": sources, "rows": truth})


def verify_export():
    samples, target = runner.load(STIMULI), runner.load(OBSERVER)
    codes = {r[k + "_sha256"]: r[k] for r in samples["rows"] for k in ("before", "after")}
    require(assemble(physical(), codes) == (samples, target), "inconsistent published pairs or sign table")
    return samples, target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--private", type=Path)
    parser.add_argument("--sensor", type=Path)
    args = parser.parse_args()
    require(bool(args.sensor) == bool(args.private), "both private files and sensor required")
    if args.sensor:
        sessions = physical()
        binary = args.sensor.resolve(strict=True)
        measured = assemble(sessions, measure(sessions, args.private, binary))
        if args.command == "record":
            require(fingerprint(binary) == SENSOR and not (STIMULI.exists() or OBSERVER.exists()),
                    "changed sensor or duplicate export")
            RESULTS.mkdir(exist_ok=True)
            runner.save(STIMULI, measured[0])
            runner.save(OBSERVER, measured[1])
        require(measured == verify_export(), "independent retinal export differs")
    elif args.command == "record":
        raise ValueError("recording needs private files")
    rows, target = verify_export()
    print(len(rows["rows"]), "pairs,", sum(r["blocked"] for r in target["rows"]), "at the edge")


if __name__ == "__main__":
    main()
