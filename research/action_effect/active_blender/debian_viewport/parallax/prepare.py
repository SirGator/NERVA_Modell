"""Generate two unrendered meshes with identical central projection and opposite depth order."""

import os
from pathlib import Path
import sys

import bpy

# Equal angular dimensions, asymmetric non-periodic contrast inside the panel.
TEXTURES = (
    ("010110", "111001", "001010", "100111", "011100", "110010"),
    ("101001", "000111", "011010", "101101", "110000", "001110"),
)
PAINT = (
    ((0.03, 0.30, 0.48), (0.04, 0.62, 0.85)),
    ((0.55, 0.16, 0.025), (0.90, 0.37, 0.05)),
)


def panel(side, depth):
    center = (-0.18, 0.18)[side]
    coordinates = [(i / 6 - 0.5) * 0.16 for i in range(7)]
    vertices = [((center + x) * depth, y * depth, -depth) for y in coordinates for x in coordinates]
    for shade, color in enumerate(PAINT[side]):
        faces = []
        for y, row in enumerate(TEXTURES[side]):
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
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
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
