"""Generate two independent visual families, each with a physical depth swap."""

import importlib.util
import os
from pathlib import Path
import sys

import bpy


APPEARANCES = {
    "source": (
        (-0.162, -0.049, ((0.025, 0.30, 0.56), (0.055, 0.72, 0.95)),
         ("100001", "001110", "111111", "101101", "010100", "011010")),
        (0.162, 0.049, ((0.53, 0.16, 0.015), (0.98, 0.26, 0.045)),
         ("010101", "101100", "011001", "111011", "001001", "100010")),
    ),
    "heldout": (
        (-0.177, 0.085, ((0.58, 0.125, 0.02), (0.87, 0.315, 0.05)),
         ("001011", "110010", "010110", "010101", "100111", "101000")),
        (0.177, -0.085, ((0.015, 0.17, 0.45), (0.03, 0.52, 0.93)),
         ("011110", "010001", "100010", "010110", "101001", "110101")),
    ),
}


def prepare(root):
    if Path(os.environ["BLENDER_USER_CONFIG"]).resolve() != root or bpy.app.version != (4, 5, 3):
        raise ValueError("use dedicated configuration with Blender 4.5.3")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    import render

    script = Path(__file__).resolve().parents[1] / "family_transfer/prepare.py"
    spec = importlib.util.spec_from_file_location("nerva_panels", script)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    for name, appearance in APPEARANCES.items():
        folder = root / name
        folder.mkdir()
        builder.PANELS = appearance
        for name, depths in (("near_left", (4, 8)), ("near_right", (8, 4))):
            dest = folder / name
            dest.mkdir()
            scene = render.configure()
            scene.camera.data.passepartout_alpha = 1.0
            scene.render.engine = "BLENDER_WORKBENCH"
            for side, depth in enumerate(depths):
                builder.panel(side, depth)
            bpy.ops.wm.save_as_mainfile(filepath=str(dest / "camera.blend"), copy=True)


if __name__ == "__main__":
    prepare(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
