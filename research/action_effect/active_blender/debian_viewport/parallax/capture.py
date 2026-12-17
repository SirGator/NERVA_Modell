"""Fresh Debian Blender guests, same physical bank in translation and rotation."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
import json
from math import atan
from multiprocessing import get_context
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import traceback
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import capture as viewport
from ..transfer import capture as physical

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SCENES = ("near_left", "near_right")
CONDITIONS = ("translation", "rotation")
CASES = tuple(product(SCENES, CONDITIONS))
STEP = 0.25
YAW = atan(STEP / 6.0)


def operator(condition):
    require(condition in CONDITIONS, "unsupported camera")
    source = (viewport.HERE / "viewport.py").read_text()
    old = "context.scene.camera.location.x = self.pose * 0.25"
    require(source.count(old) == 1, "changed camera convention")
    if condition == "rotation":
        source = source.replace(old, f"context.scene.camera.rotation_euler.y = -self.pose * {YAW!r}")
    return source


def sources():
    files = (HERE / "PLAN.md", HERE / "prepare.py", Path(__file__), Path(physical.__file__),
             Path(physical.action.__file__), Path(viewport.__file__), viewport.HERE / "guest.py",
             viewport.HERE / "viewport.py", viewport.HERE.parent / "render.py", viewport.LAB / "baby0/boot.sh",
             viewport.LAB / "baby0/vm.py")
    return {"sources": {str(p.relative_to(viewport.LAB)): fingerprint(p) for p in files},
            "operators": {name: sha256(operator(name).encode()).hexdigest() for name in CONDITIONS},
            "schedule": list(physical.schedule("left")), "step": STEP, "yaw": YAW}


def metadata(assets, scenes):
    require("-nic none" in viewport.boot_script() and "readonly=on" in viewport.boot_script(),
            "network or disk contract changed")
    common = {f: fingerprint(assets / f) for f in ("blender.ext4", "userpref.blend")}
    distinct = {scene: fingerprint(scenes / scene / "camera.blend") for scene in SCENES}
    require(len(set(distinct.values())) == 2, "scene identities collide")
    for scene, filename in product(SCENES, common):
        require((scenes / scene / filename).samefile(assets / filename), "unpaired media")
    baseline = runner.load(physical.HERE / "results/observations.json.gz")
    info = sources() | {"assets": common, "scenes": distinct, "platform": viewport.display.metadata()}
    require(all(info[k] == baseline[k] for k in ("assets", "platform")), "different platform or sensor")
    return info


def collect(root, scene, condition):
    folder = root / f"{scene}-{condition}"
    folder.mkdir(mode=0o700)
    session = {"scene": scene, "condition": condition, "error": None}
    try:
        # Only the camera transform changes. Input handling, HUD and HID checks stay identical.
        with TemporaryDirectory(prefix="nerva-plane-optics-") as work:
            stage = Path(work)
            shutil.copyfile(viewport.HERE / "guest.py", stage / "guest.py")
            (stage / "viewport.py").write_text(operator(condition))
            with patch.object(viewport, "HERE", stage), viewport.guest(root / "scenes" / scene, folder) as vm:
                session.update(physical.lap(vm, folder, "left"))
    except Exception as error:
        (folder / "error.log").write_text(traceback.format_exc())
        journal = folder / "journal.jsonl"
        partial = [json.loads(row) for row in journal.read_text().splitlines()] if journal.exists() else []
        session.update(error=type(error).__name__, rows=partial)
    runner.save(folder / "completed.json.gz", session)
    print(scene, condition, session["error"] or "complete", len(session["rows"]), flush=True)
    return session


def capture(root, assets):
    require(not root.is_relative_to(viewport.LAB.parent) and not (root / "sources.json").exists(),
            "use fresh private storage outside git")
    scenes = root / "scenes"
    for scene, filename in product(SCENES, ("blender.ext4", "userpref.blend")):
        (scenes / scene / filename).symlink_to(assets / filename)
    info = metadata(assets, scenes)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        sessions = [workers.submit(collect, root, *case) for case in CASES]
        sessions = [job.result() for job in sessions]
    require(metadata(assets, scenes) == info, "changed inputs")
    require(not any(s["error"] for s in sessions), "incomplete guest journals retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(strict=True), args.assets.resolve(strict=True))
