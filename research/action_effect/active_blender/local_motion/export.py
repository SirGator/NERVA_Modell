"""Export paired native tonic packets and a separate optical observer table."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from itertools import product
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from PIL import Image

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from .. import sensor

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
STIMULI = RESULTS / "stimuli.json"
OBSERVER = RESULTS / "observer.json"
ACTIONS = (("left", -1), ("right", 1), ("wait", 0))
FAMILY = ("pilot", "offset", "silhouette")
KINDS = ("cyan_near", "amber_near")
POSES = tuple(range(-3, 4))
CONDITIONS = ("translation", "rotation")
GRID = (32, 20)


def load_images(rendered, manifest, rgb_dir):
    require(manifest["resolution"] == [1280, 800], "wrong framebuffer shape")
    scenes = tuple(f"{family}_{kind}" for family, kind in product(FAMILY, KINDS))
    require(set(scenes) == set(manifest["scenes"]), "missing scene family")
    frames = {}
    for frame in manifest["images"]:
        case, condition, pose = frame["scene"], frame["condition"], frame["pose"]
        key = case, condition, pose
        suffix = f"{case}_{condition}_{pose:+d}.png"
        require(key not in frames and frame["png"] == suffix, "invalid render index")
        expected_x = manifest["camera_step"] * pose if condition == "translation" else 0.0
        expected_yaw = -manifest["yaw_step_radians"] * pose if condition == "rotation" else 0.0
        require(abs(frame["camera_x"] - expected_x) < 1e-6 and abs(frame["yaw_radians"] - expected_yaw) < 1e-6,
                "camera transform does not match the capture protocol")
        with Image.open(rendered / suffix) as image:
            require(image.mode == "RGB" and image.size == (1280, 800), "rendered RGB format changed")
            rgb = image.tobytes()
        digest = sha256(rgb).hexdigest()
        destination = rgb_dir / f"{digest}.rgb"
        if not destination.exists():
            destination.write_bytes(rgb)
        frames[key] = {"sha256": digest, "path": destination, "markers": sensor.marker_centroids(rgb)}
    require(set(frames) == set(product(scenes, CONDITIONS, POSES)), "incomplete render series")
    return frames


def encode(binary, frames):
    paths = sorted({row["path"] for row in frames.values()})
    codes = {}
    address_max = 6 * GRID[0] * GRID[1]
    for chunk in range(0, len(paths), 40):
        batch = paths[chunk:chunk + 40]
        request = "".join(json.dumps(str(p)) + "\n" for p in batch)
        response = run([binary, "--retina", "32x20"], input=request, capture_output=True, text=True, timeout=90, check=True)
        for path, line in zip(batch, response.stdout.splitlines(), strict=True):
            pulses = json.loads(line)["actual"]["contrast_1"]
            pairs = [tuple(x) for x in pulses]
            require(pairs == sorted(set(pairs)) and all(1 <= time <= 3000 and 0 <= address < address_max
                                                       for time, address in pairs), "invalid fine-grid tonic packets")
            codes[path.stem] = pulses
    require(len(codes) == len(paths), "incomplete native receptor export")
    return codes


def paired(manifest, frames, codes):
    pairs = []
    audit = []
    for scene, condition in product(sorted(manifest["scenes"]), CONDITIONS):
        metadata = manifest["scenes"][scene]
        split = metadata["split"]
        require(split in ("pilot", "holdout"), "unknown registered split")
        starts = (-1, 0, 1) if split == "pilot" else (-2, 2)
        near = "cyan" if metadata["cyan_depth"] < metadata["amber_depth"] else "amber"
        for pose, (key, step) in product(starts, ACTIONS):
            a, b = frames[scene, condition, pose], frames[scene, condition, pose + step]
            before, after = a["sha256"], b["sha256"]
            identifiers = {"scene": scene, "condition": condition, "pose": pose, "key": key, "split": split,
                           "before_pose": pose, "after_pose": pose + step, "before_sha256": before,
                           "after_sha256": after}
            pairs.append({**identifiers, "before": codes[before], "after": codes[after]})
            markers = {}
            for name in ("cyan", "amber"):
                starting, ending = a["markers"][name], b["markers"][name]
                markers[name] = {"before_px": [starting["x_px"], starting["y_px"]],
                                 "after_px": [ending["x_px"], ending["y_px"]],
                                 "dx_px": round(ending["x_px"] - starting["x_px"], 5),
                                 "dy_px": round(ending["y_px"] - starting["y_px"], 5),
                                 "area_px": [starting["pixels"], ending["pixels"]]}
            audit.append({**identifiers, "markers": markers, "near": near, "retinal_direction": -step,
                          "motion_type": "wait" if step == 0 else condition})
    return pairs, audit


def capture(rendered, binary):
    manifest_path = rendered / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    with TemporaryDirectory(prefix="nerva-motion-rgb-") as temp:
        frames = load_images(rendered, manifest, Path(temp))
        codes = encode(binary, frames)
    pairs, audit = paired(manifest, frames, codes)
    require(len(pairs) == len(audit) == 84, "incomplete preregistered matrix")
    dimensions = {"width": GRID[0], "height": GRID[1], "channels": 6}
    sources = {p.name: checksum(p) for p in (binary, manifest_path, Path(__file__), HERE / "scene.py", HERE / "PLAN.md",
                                                HERE.parents[2] / "examples" / "baby1_sensor.rs",
                                                HERE.parents[2] / "sensor_adaptation" / "receptors.rs")}
    return {"grid": dimensions, "sources": sources, "rows": pairs}, {
        "camera": {k: v for k, v in manifest.items() if k != "images"}, "sources": sources, "rows": audit}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay"))
    parser.add_argument("--sensor", required=True, type=Path)
    parser.add_argument("--rendered", required=True, type=Path)
    args = parser.parse_args()
    samples, observer = capture(args.rendered.resolve(), args.sensor.resolve(strict=True))
    if args.mode == "record":
        require(not STIMULI.exists() and not OBSERVER.exists(), "record would replace an earlier capture")
        RESULTS.mkdir(exist_ok=True)
        runner.save(STIMULI, samples)
        runner.save(OBSERVER, observer)
    else:
        require(runner.load(STIMULI) == samples and runner.load(OBSERVER) == observer, "replayed RGB or tonic differs")
    counts = Counter((r["split"], r["condition"]) for r in samples["rows"])
    print(dict(counts))


if __name__ == "__main__":
    main()
