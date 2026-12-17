"""Capture all fixed interior branches and two fixed-origin yaw controls."""

import argparse
from hashlib import sha256
from math import atan
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import traceback
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .scene_spec import CASE, DEPTHS, SCENES
from .. import prospective_choice
from ..step_confirmation import capture as independent
from ..step_live import study as live
from ..step_live_choice.study import execute

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "results/observations.json.gz"
YAW_UNIT = atan(0.30 / 6) / 3
MEDIA = ("blender.ext4", "userpref.blend")
PORTS = {"up": 0, "down": 1, "wait": "wait"}
OPPOSITE = {"up": "down", "down": "up"}


def operator(mode):
    source = live.step.operator()
    if mode == "translation":
        return source
    old = "context.scene.camera.location.x = self.pose * 0.1"
    require(mode == "rotation" and source.count(old) == 1, "changed camera convention")
    return source.replace(old, f"context.scene.camera.rotation_euler.y = -self.pose * {YAW_UNIT!r}")


def published_reference():
    require(fingerprint(independent.ARCHIVE) == prospective_choice.CONFIRMATION_SHA, "reference archive changed")
    return runner.load(independent.ARCHIVE)


def metadata(private, assets):
    viewport = live.VIEWPORT
    common = {f: fingerprint(assets / f) for f in MEDIA}
    platform = viewport.display.metadata()
    reference = published_reference()
    require(reference["assets"] == common and reference["platform"] == platform, "physical platform changed")
    require("-nic none" in viewport.boot_script() and "readonly=on" in viewport.boot_script(), "unsafe guest")
    scenes = {}
    for family in SCENES:
        for depth in DEPTHS:
            folder = private / "scenes" / family / depth
            require(all((folder / f).samefile(assets / f) for f in MEDIA), "unpaired media")
            scenes[f"{family}/{depth}"] = fingerprint(folder / "camera.blend")
    require(len(set(scenes.values())) == 4 and set(scenes.values()).isdisjoint(reference["scenes"].values()),
            "reused physical scene")
    files = (HERE / "PLAN.md", HERE / "scene_spec.py", HERE / "prepare.py", Path(__file__),
             Path(live.step.__file__), live.VIEWPORT.HERE / "viewport.py")
    return {"sources": {str(p.relative_to(viewport.LAB)): fingerprint(p) for p in files},
            "scene_sha256": scenes, "assets": common, "platform": platform, "case": [list(case) for case in CASE],
            "yaw_unit": YAW_UNIT, "translation_unit": live.step.UNIT,
            "operators": {m: sha256(operator(m).encode()).hexdigest() for m in ("translation", "rotation")},
            "reference_sha256": prospective_choice.CONFIRMATION_SHA,
            "old_step_sha256": prospective_choice.SOURCE_SHA, "fine_sensor": live.FINE}


def lap(vm, folder, family):
    from time import monotonic_ns

    disks = [entry["inserted"]["ro"] for entry in vm.request("query-block")]
    require(disks == [True, True], "unexpected physical media")
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    current = live.IMAGE.save(frames, live.VIEWPORT.stable(vm))
    positions, pose, rows, trials = {"0": current.key}, 0, [], []
    begin = monotonic_ns()
    with (folder / "journal.jsonl").open("x") as journal:
        def act(key):
            nonlocal current, pose
            current, receipt = execute(vm, frames, current, pose, key, begin)
            pose = receipt["after_pose"]
            positions.setdefault(str(pose), current.key)
            receipt["step"] = len(rows) + 1
            rows.append(receipt)
            live.append(journal, receipt)
            return receipt

        for action in SCENES[family]["order"]:
            require(pose == 0, "trial did not begin at center")
            a, b, c = act("down"), act("up"), act(action)
            require((a["after_pose"], b["after_pose"]) == (-3, 0) and abs(pose) <= 3, "trial reached a boundary")
            trials.append({"key": action, "port": PORTS[action], "steps": [a["step"], b["step"], c["step"]],
                           "a": a["after"], "b": b["after"], "c": c["after"]})
            if action != "wait":
                act(OPPOSITE[action])
    require(len(rows) == 11 and len(trials) == 3 and pose == 0, "unexpected physical trial count")
    return {"rows": rows, "camera_positions": positions, "readonly": disks, "trials": trials}


def name(case):
    return "-".join(case)


def capture(private, assets):
    viewport = live.VIEWPORT
    require(not private.is_relative_to(viewport.LAB.parent) and not (private / "sources.json").exists(),
            "choose fresh private storage outside git")
    for family in SCENES:
        for placement in DEPTHS:
            for filename in MEDIA:
                (private / "scenes" / family / placement / filename).symlink_to(assets / filename)
    info = metadata(private, assets)
    runner.save(private / "sources.json", info)
    sessions = []
    for family, mode, placement in CASE:
        folder = private / name((family, mode, placement))
        folder.mkdir(mode=0o700)
        session = {"family": family, "mode": mode, "placement": placement}
        try:
            with TemporaryDirectory(prefix="stage-", dir=private) as temp:
                stage = Path(temp)
                shutil.copyfile(viewport.HERE / "guest.py", stage / "guest.py")
                (stage / "viewport.py").write_text(operator(mode))
                with patch.object(viewport, "HERE", stage), patch.object(live.ACTION, "endpoint", live.step.endpoint):
                    with viewport.guest(private / "scenes" / family / placement, folder) as vm:
                        session.update(lap(vm, folder, family))
        except Exception as error:
            (folder / "error.log").write_text(traceback.format_exc())
            session["error"] = type(error).__name__
        runner.save(folder / "completed.json.gz", session)
        sessions.append(session)
        print(family, mode, placement, session.get("error", len(session.get("trials", []))), flush=True)
    require(metadata(private, assets) == info, "changed recording inputs")
    require(all("error" not in session for session in sessions), "incomplete physical journals retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), args.assets.resolve())
