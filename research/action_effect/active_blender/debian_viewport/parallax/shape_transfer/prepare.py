"""Save actual modal Blender scenes with equal static rays per depth twin."""

import os
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2]))

import render
from scene_spec import DEPTHS, SCENES, TICK, cells


def panel(spec, depth):
    hue, shape, cx, cy, palette, pattern = spec
    vertices = [((cx + TICK * (x - 4)) * depth, (cy + TICK * (y - 4)) * depth, -depth)
                for y in range(9) for x in range(9)]
    faces = [[], []]
    for i, j in cells(shape):
        shade = int((11 * i + 7 * j + (i // 2) * (j % 3) + pattern) % 13 < 6)
        start = 9 * j + i
        faces[shade].append((start, start + 1, start + 10, start + 9))
    for shade, color in enumerate(palette):
        name = f"{hue}-{shape}-{shade}"
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices, [], faces[shade])
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        obj.color = (*color, 1)
        bpy.context.collection.objects.link(obj)


def prepare(root):
    if Path(os.environ["BLENDER_USER_CONFIG"]).resolve() != root or bpy.app.version != (4, 5, 3):
        raise ValueError("use dedicated configuration with the pinned Blender version")
    for family, spec in SCENES.items():
        for label, depths in DEPTHS.items():
            dest = root / family / label
            dest.mkdir(parents=True)
            scene = render.configure()
            scene.camera.data.passepartout_alpha = 1.0
            scene.render.engine = "BLENDER_WORKBENCH"
            for definition, depth in zip(spec["panels"], depths, strict=True):
                panel(definition, depth)
            bpy.ops.wm.save_as_mainfile(filepath=str(dest / "camera.blend"), copy=True)


if __name__ == "__main__":
    prepare(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
