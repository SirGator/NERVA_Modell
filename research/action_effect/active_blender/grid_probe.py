"""Compare available signed motion cues at two existing receptor resolutions."""

import argparse
import json
from collections import Counter
from itertools import product
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from . import sensor

ARCHIVE = sensor.RESULTS / "grid_probe.json"
GRIDS = {"8x8": "coarse", "32x20": "fine"}


def packets_for(frames, work):
    raw_files = {}
    for frame in frames.values():
        key = frame["rgb_sha256"]
        if key not in raw_files:
            path = work / f"{key}.rgb"
            path.write_bytes(frame["rgb"])
            raw_files[key] = path
    transitions = {}
    cache = {}
    for scene, condition, phase, (key, step) in product(
        sensor.SCENES, sensor.CONDITIONS, ("entry", "continuation"), sensor.ACTIONS.items()
    ):
        if not step:
            continue
        before, after = (-step, 0) if phase == "entry" else (0, step)
        left, right = (frames[scene, condition, p]["rgb_sha256"] for p in (before, after))
        if (left, right) not in cache:
            result = json.loads(check_output([sensor.room.detail.BINARY, raw_files[left], raw_files[right]], timeout=15))
            require(all(result[name]["stationary_nonzero"] == 0 for name in GRIDS.values()), "invalid static response")
            cache[left, right] = {grid: result[name]["standard_8"] for grid, name in GRIDS.items()}
        transitions[scene, condition, phase, key] = cache[left, right]
    return transitions


def tally(transitions):
    results = []
    for condition, phase, key, grid in product(sensor.CONDITIONS, ("entry", "continuation"), ("left", "right"), GRIDS):
        left, right = (transitions[scene, condition, phase, key][grid] for scene in sensor.SCENES)
        a, b = [{address for _, address in p} for p in (left, right)]
        results.append({"condition": condition, "phase": phase, "key": key, "grid": grid,
                        "distinct_carriers": [len(a), len(b)], "exclusive_carriers": [len(a - b), len(b - a)],
                        "shared_fraction": len(a & b) / len(a | b) if a | b else 1.0,
                        "same_timed_effect": left == right,
                        "timed_only_disagreement": a == b and left != right})
    return results


def measure(rendered):
    manifest_path = rendered / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    files = sensor.read_images(rendered, manifest)
    expected = {(r["scene"], r["condition"], r["pose"]): r["rgb_sha256"] for r in runner.load(sensor.ARCHIVE)["frames"]}
    require({k: r["rgb_sha256"] for k, r in files.items()} == expected, "does not match the measured Blender sequence")
    with TemporaryDirectory(prefix="nerva-blender-grid-") as temp:
        transitions = packets_for(files, Path(temp))
    return {"input": checksum(sensor.ARCHIVE), "binary": checksum(sensor.room.detail.BINARY), "rows": tally(transitions)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay"))
    parser.add_argument("--rendered", required=True, type=Path)
    args = parser.parse_args()
    data = measure(args.rendered)
    if args.mode == "replay":
        require(runner.load(ARCHIVE) == data, "resolution comparison does not reproduce")
    else:
        require(not ARCHIVE.exists(), "record would replace an earlier result")
        runner.save(ARCHIVE, data)
    counts = Counter((r["condition"], r["grid"]) for r in data["rows"] if any(r["exclusive_carriers"]))
    print(dict(counts))


if __name__ == "__main__":
    main()
