"""A separate appearance family for the monocular movement assay."""

import os
from pathlib import Path
import sys

import bpy

# Left is now amber, right is cyan. Both patterns and their contrast change.
PANELS = (
    (-0.15, 0.07, ((0.66, 0.23, 0.03), (1.0, 0.33, 0.065)),
     ("001101", "010100", "110011", "101111", "100010", "010101")),
    (0.15, -0.07, ((0.035, 0.24, 0.58), (0.075, 0.55, 1.0)),
     ("111010", "010110", "110101", "001000", "010111", "110000")),
)


def panel(side, depth):
    cx, cy, palette, pattern = PANELS[side]
    grid = [(i / 6 - 0.5) * 0.16 for i in range(7)]
    vertices = [((cx + x) * depth, (cy + y) * depth, -depth) for y in grid for x in grid]
    for shade, color in enumerate(palette):
        faces = []
        for y, row in enumerate(pattern):
            for x, bit in enumerate(row):
                if int(bit) == shade:
                    i = y * 7 + x
                    faces.append((i, i + 1, i + 8, i + 7))
        name = f"Panel-{side}-{shade}"
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        obj.color = (*color, 1.0)
        bpy.context.collection.objects.link(obj)


def prepare(root):
    if Path(os.environ["BLENDER_USER_CONFIG"]).resolve() != root or bpy.app.version != (4, 5, 3):
        raise ValueError("use dedicated configuration with Blender 4.5.3")
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    import render

    for name, depths in (("near_left", (4, 8)), ("near_right", (8, 4))):
        folder = root / name
        folder.mkdir()
        scene = render.configure()
        scene.camera.data.passepartout_alpha = 1.0
        scene.render.engine = "BLENDER_WORKBENCH"
        for side, depth in enumerate(depths):
            panel(side, depth)
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / "camera.blend"), copy=True)


if __name__ == "__main__":
    prepare(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
