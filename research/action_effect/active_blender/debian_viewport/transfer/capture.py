"""Balanced physical transfers. No learned policy or scoring during guest execution."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from multiprocessing import get_context
from pathlib import Path
import traceback

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import capture as viewport
from ..native_choice import capture as action


HERE = Path(__file__).resolve().parent
SCENES = ("light", "mirror")
ORDERS = ("left", "right")
CASES = tuple(product(SCENES, ORDERS))


def schedule(first):
    require(first in ORDERS, "unknown order")
    other = ORDERS[1 - ORDERS.index(first)]
    keys = [first] * 3 + [other] * 5 + [first] * 2
    return tuple(step for key in keys for step in ("wait", key))


def sources():
    files = [HERE / "PLAN.md", HERE / "prepare.py", Path(__file__), Path(action.__file__),
             Path(viewport.__file__), viewport.HERE / "viewport.py", viewport.HERE / "guest.py",
             viewport.HERE.parent / "render.py", viewport.LAB / "baby0/boot.sh", viewport.LAB / "baby0/vm.py"]
    return {str(p.relative_to(viewport.LAB)): fingerprint(p) for p in files}


def metadata(assets, scenes):
    require("-nic none" in viewport.boot_script() and "readonly=on" in viewport.boot_script(),
            "network or disk contract changed")
    common = {f: fingerprint(assets / f) for f in ("blender.ext4", "userpref.blend")}
    distinct = {scene: fingerprint(scenes / scene / "camera.blend") for scene in SCENES}
    require(len({*distinct.values(), fingerprint(assets / "camera.blend")}) == 3, "scene identities collide")
    for scene, filename in product(SCENES, common):
        require((scenes / scene / filename).samefile(assets / filename), "unpaired media")
    return {"sources": sources(), "assets": common, "scenes": distinct, "platform": viewport.display.metadata()}


def lap(vm, folder, first):
    devices = vm.request("query-block")
    readonly = [device["inserted"]["ro"] for device in devices]
    require(readonly == [True, True], "unexpected media")
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    before = action.live.IMAGE.save(frames, viewport.stable(vm))
    positions, pose, rows = {"0": before.key}, 0, []
    with (folder / "journal.jsonl").open("x") as journal:
        for step, key in enumerate(schedule(first), 1):
            after, hardware = action.execute(vm, frames, before, pose, key)
            pose = hardware["after_pose"]
            positions.setdefault(str(pose), after.key)
            row = {"step": step, "key": key, "before": before.key, "after": after.key, **hardware}
            print(json.dumps(row, sort_keys=True), file=journal, flush=True)
            rows.append(row)
            before = after
    return {"rows": rows, "camera_positions": positions, "readonly": readonly}


def collect(root, scene, first):
    folder = root / f"{scene}-{first}"
    folder.mkdir(mode=0o700)
    session = {"scene": scene, "first": first, "error": None}
    try:
        with viewport.guest(root / "scenes" / scene, folder) as vm:
            session.update(lap(vm, folder, first))
    except Exception as error:
        (folder / "error.log").write_text(traceback.format_exc())
        journal = folder / "journal.jsonl"
        partial = [json.loads(row) for row in journal.read_text().splitlines()] if journal.exists() else []
        session.update(error=type(error).__name__, rows=partial)
    runner.save(folder / "completed.json.gz", session)
    print(scene, first, session["error"] or "complete", len(session["rows"]), flush=True)
    return session


def capture(root, assets):
    require(not root.is_relative_to(viewport.LAB.parent) and not (root / "sources.json").exists(),
            "use a fresh directory outside the repository")
    scenes = root / "scenes"
    for scene, filename in product(SCENES, ("blender.ext4", "userpref.blend")):
        (scenes / scene / filename).symlink_to(assets / filename)
    info = metadata(assets, scenes)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(collect, root, scene, order) for scene, order in CASES]
        sessions = [job.result() for job in jobs]
    require(metadata(assets, scenes) == info, "guest inputs changed")
    require(not any(s["error"] for s in sessions), "incomplete guest journals preserved")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(strict=True), args.assets.resolve(strict=True))
