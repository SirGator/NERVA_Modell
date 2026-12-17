"""Two baseline lengths, four physical actions, continuous camera histories."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
import json
from multiprocessing import get_context
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from time import monotonic_ns
import traceback
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import capture as base
from ..family_transfer import capture as prior

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
PREVIOUS = "5adf721513df048d742cfe65025240b0a10c3a7bb7166a3ad5040caeab8f678e"
FAMILIES = ("source", "heldout")
CASES = tuple(product(FAMILIES, base.SCENES))
PORTS = ("right", "down", "left", "up")
DELTA = {"right": 2, "down": -3, "left": -2, "up": 3, "wait": 0}
BY_STEP = {v: k for k, v in DELTA.items()}
UNIT = 0.1
BLOCKS = tuple(product((2, 3), (2, 3), (1, -1)))


def schedule():
    steps = []
    for i, j, sign in BLOCKS:
        steps.extend([0, -i * sign, i * sign, j * sign, i * sign])
        if i == j == 3:
            steps.extend([2 * sign, 3 * sign])
        steps.extend([-i * sign, -j * sign])
    return [BY_STEP[d] for d in steps]


def endpoint(position, key):
    require(-6 <= position <= 6 and key in DELTA, "unregistered key or camera pose")
    return max(-6, min(6, position + DELTA[key]))


def operator():
    original = base.operator("translation")
    for old, new in (('{"LEFT_ARROW": -1, "RIGHT_ARROW": 1}',
                      '{"LEFT_ARROW": -2, "RIGHT_ARROW": 2, "UP_ARROW": 3, "DOWN_ARROW": -3}'),
                     ("max(-2, min(2, self.pose + direction))", "max(-6, min(6, self.pose + direction))"),
                     ("self.pose * 0.25", "self.pose * 0.1")):
        require(original.count(old) == 1, "changed camera convention")
        original = original.replace(old, new)
    return original


def sources():
    files = (HERE / "PLAN.md", HERE / "prepare.py", Path(__file__), prior.HERE / "prepare.py")
    lab = base.viewport.LAB
    return {"sources": {str(p.relative_to(lab)): fingerprint(p) for p in files},
            "operator": sha256(operator().encode()).hexdigest(), "unit": UNIT, "ports": list(PORTS),
            "schedule": schedule(), "reference": prior.TRAINING, "previous": PREVIOUS}


def metadata(assets, scenes):
    ref = prior.reference()
    require(fingerprint(prior.ARCHIVE) == PREVIOUS, "previous appearance capture changed")
    common = {f: fingerprint(assets / f) for f in ("blender.ext4", "userpref.blend")}
    require("-nic none" in base.viewport.boot_script() and "readonly=on" in base.viewport.boot_script(),
            "network or disk contract changed")
    images = {}
    for family, scene in CASES:
        folder = scenes / family / scene
        require(all((folder / f).samefile(assets / f) for f in common), "unpaired media")
        images[f"{family}/{scene}"] = fingerprint(folder / "camera.blend")
    platform = base.viewport.display.metadata()
    require(ref["assets"] == common and ref["platform"] == platform and len(set(images.values())) == 4,
            "different experiment implementation or duplicated appearance")
    return sources() | {"assets": common, "scenes": images, "platform": platform}


def lap(vm, folder):
    readonly = [device["inserted"]["ro"] for device in vm.request("query-block")]
    require(readonly == [True, True], "unexpected media")
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    before = base.physical.action.live.IMAGE.save(frames, base.viewport.stable(vm))
    positions, pose, rows = {"0": before.key}, 0, []
    start = monotonic_ns()
    with (folder / "journal.jsonl").open("x") as journal:
        for index, key in enumerate(schedule(), 1):
            after, hardware = base.physical.action.execute(vm, frames, before, pose, key)
            pose = hardware["after_pose"]
            positions.setdefault(str(pose), after.key)
            row = {"step": index, "key": key, "before": before.key, "after": after.key, **hardware,
                   "elapsed_us": (monotonic_ns() - start) // 1_000}
            print(json.dumps(row, sort_keys=True), file=journal, flush=True)
            rows.append(row)
            before = after
    return {"rows": rows, "camera_positions": positions, "readonly": readonly}


def collect(root, family, scene):
    folder = root / f"{family}-{scene}"
    folder.mkdir(mode=0o700)
    session = {"family": family, "scene": scene, "condition": "translation", "error": None}
    try:
        # Apply the registered step size and limits only in this dedicated worker.
        with TemporaryDirectory(prefix="nerva-displacement-") as work:
            stage = Path(work)
            shutil.copyfile(base.viewport.HERE / "guest.py", stage / "guest.py")
            (stage / "viewport.py").write_text(operator())
            with patch.object(base.viewport, "HERE", stage), patch.object(base.physical.action, "endpoint", endpoint):
                with base.viewport.guest(root / "scenes" / family / scene, folder) as vm:
                    session.update(lap(vm, folder))
    except Exception as error:
        (folder / "error.log").write_text(traceback.format_exc())
        journal = folder / "journal.jsonl"
        partial = [json.loads(row) for row in journal.read_text().splitlines()] if journal.exists() else []
        session.update(error=type(error).__name__, rows=partial)
    runner.save(folder / "completed.json.gz", session)
    print(family, scene, session["error"] or "complete", len(session["rows"]), flush=True)
    return session


def capture(root, assets):
    require(not root.is_relative_to(base.viewport.LAB.parent) and not (root / "sources.json").exists(),
            "use fresh private storage outside git")
    scenes = root / "scenes"
    for family, scene in CASES:
        for filename in ("blender.ext4", "userpref.blend"):
            (scenes / family / scene / filename).symlink_to(assets / filename)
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
    capture(args.private.resolve(), args.assets.resolve(strict=True))
