"""Create the unrendered Blender scene used inside the Debian guest."""

import os
from pathlib import Path
import sys

import bpy


def main(output):
    user_config = os.environ.get("BLENDER_USER_CONFIG")
    if not user_config or Path(user_config).resolve() != output.parent:
        raise ValueError("BLENDER_USER_CONFIG must point to the private asset folder")
    sys.path.insert(0, str(Path(__file__).parent.parent))
    import render

    scene = render.configure()
    scene.camera.data.passepartout_alpha = 1.0
    palette = ((0.04, 0.62, 0.85), (0.90, 0.37, 0.05))
    paints = [[render.material(f"{index}-{face}", color) for face in range(3)]
              for index, color in enumerate(palette)]
    render.arrange(render.NEAR, render.FAR, paints)
    for obj in scene.objects:
        if obj.type == "MESH":
            obj.color = (*palette[0 if obj.name.startswith("Cyan") else 1], 1.0)
    scene.render.engine = "BLENDER_WORKBENCH"
    bpy.context.preferences.view.show_splash = False
    bpy.ops.wm.save_userpref()
    bpy.ops.wm.save_as_mainfile(filepath=str(output))


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
