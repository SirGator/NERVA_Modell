"""Render independent Blender scene families with fixed camera actions."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import render as camera_model


POSES = tuple(range(-3, 4))
CONDITIONS = ("translation", "rotation")
FAMILIES = (
    ("pilot", ((-0.150, 0.045), (0.157, -0.040)), "prism"),
    ("offset", ((-0.092, 0.082), (0.185, -0.009)), "prism"),
    ("silhouette", ((-0.176, -0.018), (0.103, 0.052)), "fork"),
)
DEPTHS = (("cyan_near", 4.4, 8.0), ("amber_near", 8.0, 4.4))
COLORS = (((0.07, 0.64, 0.83), (0.04, 0.37, 0.60), (0.07, 0.48, 0.68)),
          ((0.90, 0.36, 0.06), (0.55, 0.20, 0.04), (0.72, 0.27, 0.04)))


def shape(color, center, depth, paints, body):
    if body == "prism":
        parts = (((0.0, 0.0, 0.0), (0.096, 0.102, 0.10)),
                 ((-0.018, 0.038, -0.026), (0.119, 0.041, 0.060)),
                 ((0.025, -0.028, 0.008), (0.051, 0.045, 0.069)))
    else:
        parts = (((0.0, -0.034, 0.0), (0.129, 0.041, 0.087)),
                 ((-0.039, 0.016, -0.014), (0.045, 0.098, 0.063)),
                 ((0.035, 0.013, -0.005), (0.055, 0.080, 0.078)),
                 ((0.008, -0.056, 0.008), (0.055, 0.030, 0.075)))
    for i, (offset, size) in enumerate(parts):
        shifted = tuple(x + dx for x, dx in zip(center, offset, strict=True))
        camera_model.cuboid(f"{color} piece {i}", shifted, size, depth, paints)


def arrange(centers, depths, paints, body):
    for obj in tuple(bpy.context.scene.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)
    markers = {}
    for color, (x, y), z, surfaces in zip(("cyan", "amber"), centers, depths, paints, strict=True):
        center = (x, y, -1.0)
        shape(color, center, z, surfaces, body)
        markers[color] = Vector(tuple(v * z for v in center))
    return markers


def main():
    out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    out.mkdir(exist_ok=False)
    scene = camera_model.configure()
    paints = [[camera_model.material(f"Surface {side}-{face}", tint) for face, tint in enumerate(colors)]
              for side, colors in enumerate(COLORS)]
    images = []
    cases = {}
    for family, centers, body in FAMILIES:
        for depth_name, cyan, amber in DEPTHS:
            tag = f"{family}_{depth_name}"
            cases[tag] = {"family": family, "body": body, "split": "pilot" if family == "pilot" else "holdout",
                          "cyan_depth": cyan, "amber_depth": amber}
            markers = arrange(centers, (cyan, amber), paints, body)
            for mode in CONDITIONS:
                for pose in POSES:
                    images.append(camera_model.frame(scene, out, tag, mode, pose, markers))
    manifest = {"renderer": bpy.app.version_string, "build_hash": bpy.app.build_hash.decode(),
                "engine": scene.render.engine, "resolution": camera_model.RESOLUTION,
                "lens_mm": camera_model.LENS_MM, "sensor_width_mm": camera_model.SENSOR_WIDTH_MM,
                "camera_step": camera_model.BASELINE, "yaw_step_radians": camera_model.YAW_STEP,
                "scenes": cases, "images": images}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
