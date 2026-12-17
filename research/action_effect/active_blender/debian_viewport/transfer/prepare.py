"""Prepare two fresh, unrendered Blender scenes from the pilot geometry."""

from pathlib import Path
import sys

import bpy


def main(folder):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import render

    scene = render.configure()
    scene.camera.data.passepartout_alpha = 1.0
    palette = ((0.04, 0.62, 0.85), (0.90, 0.37, 0.05))
    paints = [[render.material(f"{index}-{face}", color) for face in range(3)]
              for index, color in enumerate(palette)]
    render.arrange(render.NEAR, render.FAR, paints)
    scene.render.engine = "BLENDER_WORKBENCH"
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    if len(meshes) != 6 or bpy.app.version != (4, 5, 3):
        raise ValueError("unexpected Blender or source scene")
    for case in ("light", "mirror"):
        folder_case = folder / case
        folder_case.mkdir()
        original = tuple(scene.world.color)
        if case == "light":
            scene.world.color = (0.18,) * 3
        for mesh in meshes:
            side = int(mesh.name.startswith("Amber"))
            if case == "light":
                mesh.color = (*((0.10, 0.52, 0.98), (0.94, 0.26, 0.08))[side], 1.0)
            else:
                mesh.color = (*palette[side], 1.0)
                offset = (-0.05 * render.NEAR, 0.055 * render.FAR)[side]
                for vertex in mesh.data.vertices:
                    vertex.co.x *= -0.8
                    vertex.co.y = vertex.co.y * 0.85 + offset
                mesh.data.update()
        bpy.ops.wm.save_as_mainfile(filepath=str(folder_case / "camera.blend"), copy=True)
        scene.world.color = original


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
