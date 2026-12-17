"""Pass Blender RGB sequences through the pre-existing NERVA receptor pathway."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from baby0.vm import require
from context_desktop_loop import study as desktop
from neural_scaling import runner
from temporal_access.study import checksum

from ..debian_goal_choice.saturation_live import room

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "receptor_transitions.json"
SUMMARY = RESULTS / "sensor_summary.json"
SCENES = ("baseline", "depth_swap")
CONDITIONS = ("translation", "rotation")
POSES = (-2, -1, 0, 1, 2)
ACTIONS = {"left": -1, "right": 1, "wait": 0}


def verify_render_manifest(manifest):
    require(manifest["resolution"] == [1280, 800], "wrong framebuffer dimensions")
    frames = {(r["scene"], r["condition"], r["pose"]): r for r in manifest["images"]}
    require(len(manifest["images"]) == len(frames) and set(frames) == set(product(SCENES, CONDITIONS, POSES)),
            "incomplete or duplicated camera sequence")
    for (scene, condition, pose), frame in frames.items():
        require(frame["png"] == f"{scene}_{condition}_{pose:+d}.png", "unexpected render filename")
        planned_x = manifest["camera_step"] * pose if condition == "translation" else 0.0
        planned_yaw = -manifest["yaw_step_radians"] * pose if condition == "rotation" else 0.0
        require(abs(frame["camera_x"] - planned_x) < 1e-6 and abs(frame["yaw_radians"] - planned_yaw) < 1e-6,
                "unmatched motion or camera center")
    return frames


def marker_centroids(rgb):
    raster = np.frombuffer(rgb, dtype=np.uint8).reshape((800, 1280, 3)).astype(np.int16)
    red, green, blue = raster.transpose(2, 0, 1)
    # These masks exist only in the observer. The receptor transforms receive all RGB bytes.
    colors = {"cyan": (blue - red > 25) & (green - red > 20), "amber": (red - blue > 25) & (green - blue > 10)}
    result = {}
    for name, mask in colors.items():
        y, x = np.where(mask)
        require(len(x) > 0, "expected visible colored surface in the camera field")
        result[name] = {"x_px": round(float(x.mean()), 5), "y_px": round(float(y.mean()), 5), "pixels": int(len(x))}
    return result


def read_images(rendered, manifest):
    indexed = verify_render_manifest(manifest)
    frames = {}
    for case, source in indexed.items():
        png = rendered / source["png"]
        with Image.open(png) as picture:
            require(picture.mode == "RGB" and picture.size == tuple(manifest["resolution"]), "unexpected PNG format")
            rgb = picture.tobytes()
        frames[case] = {**source, "rgb": rgb, "rgb_sha256": sha256(rgb).hexdigest(), "png_sha256": checksum(png),
                         "measured_marker_centers": marker_centroids(rgb)}
    return frames


def canonical(pulses):
    pairs = [tuple(p) for p in pulses]
    require(pairs == sorted(set(pairs)) and all(1 <= time <= 3000 and 0 <= channel < 384 for time, channel in pairs),
            "receptor format differs from the native signed forecaster")
    return pulses


def measure(rendered):
    source = rendered / "manifest.json"
    manifest = json.loads(source.read_text())
    frames = read_images(rendered, manifest)
    tones = {}
    effects = {}
    cross = []
    rows = []
    with TemporaryDirectory(prefix="nerva-blender-pixels-") as temp:
        temporary = Path(temp)
        for frame in frames.values():
            key = desktop.keep_rgb(temporary, frame["rgb"])
            require(key == frame["rgb_sha256"], "inconsistent RGB identity")
            if key not in tones:
                tones[key] = canonical(room.tonic(temporary, key, key))
        for scene, condition, pose, (key, step) in product(SCENES, CONDITIONS, (-1, 0, 1), ACTIONS.items()):
            before, after = frames[scene, condition, pose], frames[scene, condition, pose + step]
            pair = before["rgb_sha256"], after["rgb_sha256"]
            if pair not in effects:
                raw = room.feedback(before["rgb"], after["rgb"])
                effects[pair] = {"effect": canonical(raw["pulse"]), "changed_pixels": raw["pixels"]}
            rows.append({"scene": scene, "condition": condition, "pose": pose, "key": key,
                         "before_sha256": pair[0], "after_sha256": pair[1], "tonic": tones[pair[0]], **effects[pair]})
    for condition, pose in product(CONDITIONS, POSES):
        left, right = (frames[s, condition, pose] for s in SCENES)
        a = np.frombuffer(left["rgb"], dtype=np.uint8).reshape((-1, 3))
        b = np.frombuffer(right["rgb"], dtype=np.uint8).reshape((-1, 3))
        cross.append({"condition": condition, "pose": pose, "different_pixels": int(np.count_nonzero(np.any(a != b, axis=1))),
                      "max_channel_difference": int(np.abs(a.astype(np.int16) - b).max()),
                      "same_tonic": tones[left["rgb_sha256"]] == tones[right["rgb_sha256"]]})
    dependencies = (HERE / "PLAN.md", HERE / "render.py", Path(__file__), source, Path(room.__file__),
                    room.corpus.BINARY, room.detail.BINARY, room.THRESHOLD_LOG)
    return {"render": {k: v for k, v in manifest.items() if k != "images"},
            "sources": {str(i) + ":" + p.name: checksum(p) for i, p in enumerate(dependencies)},
            "frames": [{k: v for k, v in r.items() if k != "rgb"} for r in frames.values()],
            "cross_scene": cross, "rows": rows}


def carriers(row):
    return {address for _, address in row["effect"]}


def compare(a, b):
    p, q = carriers(a), carriers(b)
    return {"same_tonic": a["tonic"] == b["tonic"], "same_effect_carriers": p == q,
            "same_timed_effect": a["effect"] == b["effect"], "carriers": [len(p), len(q)],
            "exclusive_carriers": [len(p - q), len(q - p)],
            "carrier_jaccard": round(len(p & q) / len(p | q), 6) if p | q else 1.0}


def analyze(bundle):
    rows = {(r["scene"], r["condition"], r["pose"], r["key"]): r for r in bundle["rows"]}
    frames = {(r["scene"], r["condition"], r["pose"]): r for r in bundle["frames"]}
    require(len(rows) == len(bundle["rows"]) == 36 and set(rows) == set(product(SCENES, CONDITIONS, (-1, 0, 1), ACTIONS)),
            "incomplete measured transitions")
    checks = Counter()
    for (scene, condition, pose, key), row in rows.items():
        canonical(row["tonic"])
        canonical(row["effect"])
        before, after = frames[scene, condition, pose], frames[scene, condition, pose + ACTIONS[key]]
        require((row["before_sha256"], row["after_sha256"]) == (before["rgb_sha256"], after["rgb_sha256"]),
                "unexpected camera transition")
        if key == "wait":
            checks["quiet_wait"] += row["before_sha256"] == row["after_sha256"] and not row["effect"] and not row["changed_pixels"]
        else:
            checks[f"visible_{condition}"] += row["changed_pixels"] > 0
            checks[f"phasic_{condition}"] += bool(row["effect"])
    order = []
    for scene, key in product(SCENES, ("left", "right")):
        depths = bundle["render"]["scenes"][scene]
        near = "cyan" if depths["cyan_depth"] < depths["amber_depth"] else "amber"
        far = "amber" if near == "cyan" else "cyan"
        prior = frames[scene, "translation", 0]["measured_marker_centers"]
        after = frames[scene, "translation", ACTIONS[key]]["measured_marker_centers"]
        dx = {color: round(after[color]["x_px"] - prior[color]["x_px"], 5) for color in ("cyan", "amber")}
        ordered = abs(dx[near]) > abs(dx[far]) and dx[near] * ACTIONS[key] < 0 and dx[far] * ACTIONS[key] < 0
        order.append({"scene": scene, "action": key, "near": near, "delta_x_px": dx, "observed_in_order": ordered})
    contrasts = [{"condition": mode, "key": action, **compare(rows["baseline", mode, 0, action], rows["depth_swap", mode, 0, action])}
                 for mode, action in product(CONDITIONS, ("left", "right"))]
    direction = [{"scene": scene, "condition": mode, "pose": p, **compare(rows[scene, mode, p, "left"], rows[scene, mode, p, "right"])}
                 for scene, mode, p in product(SCENES, CONDITIONS, (-1, 0, 1))]
    center = [r for r in bundle["cross_scene"] if r["pose"] == 0]
    passed = {"same_central_tonic": len(center) == 2 and all(r["same_tonic"] for r in center),
              "translation_signal": checks["visible_translation"] == checks["phasic_translation"] == 12,
              "quiet_wait": checks["quiet_wait"] == 12,
              "depth_order_in_pixels": all(r["observed_in_order"] for r in order),
              "changed_scene_translation": all(not r["same_timed_effect"] for r in contrasts if r["condition"] == "translation"),
              "unchanged_scene_rotation": all(r["same_timed_effect"] for r in contrasts if r["condition"] == "rotation")}
    return {"passes": passed, "counts": dict(checks), "measured_motion": order,
            "cross_scene_from_center": contrasts, "opposite_keys": direction, "cross_scene_frames": bundle["cross_scene"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "verify", "replay"))
    parser.add_argument("--rendered", type=Path)
    args = parser.parse_args()
    if args.mode == "record":
        require(args.rendered is not None and not ARCHIVE.exists() and not SUMMARY.exists(), "record needs a fresh result")
        data = measure(args.rendered)
        summary = analyze(data)
        RESULTS.mkdir(exist_ok=True)
        runner.save(ARCHIVE, data)
        runner.save(SUMMARY, summary)
    else:
        data = runner.load(ARCHIVE)
        summary = analyze(data)
        require(runner.load(SUMMARY) == summary, "archived sensor summary changed")
        if args.mode == "replay":
            require(args.rendered is not None and measure(args.rendered) == data, "render-to-receptor replay changed")
    print(summary["passes"])


if __name__ == "__main__":
    main()
