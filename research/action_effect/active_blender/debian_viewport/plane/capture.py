"""Capture fixed four-key Blender transitions in one disposable Debian guest."""

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from time import monotonic_ns
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import capture as viewport


HERE = Path(__file__).resolve().parent
IMAGE = viewport.display.lab.room.capture.Image
MOVES = {"left": (-1, 0), "right": (1, 0), "down": (0, -1), "up": (0, 1), "wait": (0, 0)}


def schedule():
    center = ("wait", "left", "right", "right", "left", "up", "down", "down", "up")
    bottom_left = ("left", "left", "down", "down", "left", "down", "wait")
    snake = []
    for row in range(5):
        if row:
            snake.append("up")
        snake.extend(("right" if row % 2 == 0 else "left",) * 4)
    home = ("right", "up", "wait", "left", "down", "left", "down", "wait")
    return (*center, *bottom_left, *snake, *home)


def endpoint(position, key):
    return [max(-2, min(2, coord + delta)) for coord, delta in zip(position, MOVES[key], strict=True)]


def receipt(position, key, target, reports, event):
    require(target == endpoint(position, key), "invalid camera transition")
    expected = None if key == "wait" else {"event": key.upper() + "_ARROW", "pose": target}
    require(event == expected and reports == ([] if key == "wait" else [[key], []]),
            "unexpected QEMU or Blender event")


def sources():
    files = (HERE / "PLAN.md", HERE / "viewport.py", Path(__file__), Path(viewport.__file__),
             viewport.HERE / "guest.py", viewport.LAB / "baby0/boot.sh", viewport.LAB / "baby0/vm.py")
    return {str(p.relative_to(viewport.LAB)): fingerprint(p) for p in files}


def metadata(assets):
    require("-nic none" in viewport.boot_script() and "readonly=on" in viewport.boot_script(),
            "guest isolation changed")
    return {"sources": sources(), "assets": {f: fingerprint(assets / f) for f in viewport.ASSET_FILES},
            "platform": viewport.display.metadata()}


@contextmanager
def guest(assets, folder):
    with TemporaryDirectory(prefix="nerva-plane-app-") as work:
        stage = Path(work)
        shutil.copyfile(viewport.HERE / "guest.py", stage / "guest.py")
        shutil.copyfile(HERE / "viewport.py", stage / "viewport.py")
        with patch.object(viewport, "HERE", stage), viewport.guest(assets, folder) as vm:
            yield vm


def lap(vm, folder):
    readonly = [device["inserted"]["ro"] for device in vm.request("query-block")]
    require(readonly == [True, True], "unexpected media")
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    before = IMAGE.save(frames, viewport.stable(vm))
    position, rows = [0, 0], []
    with (folder / "journal.jsonl").open("x") as journal:
        for index, key in enumerate(schedule(), 1):
            require(vm.read() == before.content, "foreground changed before the scheduled action")
            target = endpoint(position, key)
            reports, event, started = [], None, monotonic_ns()
            vm.device.log = reports.append
            if key != "wait":
                vm.device.tap([key], "blender-camera-plane", seconds=0.025)
                event = vm.event()
            keys = [r["values"] for r in reports if r["type"] == "keys"]
            receipt(position, key, target, keys, event)
            after = IMAGE.save(frames, viewport.stable(vm, before.content, may_change=position != target))
            vm.ready()
            row = {"step": index, "key": key, "before_pose": position, "after_pose": target,
                   "before": before.key, "after": after.key, "event": event, "reports": keys,
                   "display_us": (monotonic_ns() - started) // 1_000}
            print(json.dumps(row, sort_keys=True), file=journal, flush=True)
            rows.append(row)
            before, position = after, target
    return {"rows": rows, "readonly": readonly}


def acquire(folder, assets):
    require(not folder.is_relative_to(viewport.LAB.parent), "private raw screen archive required")
    folder.mkdir(mode=0o700)
    info = metadata(assets)
    runner.save(folder / "sources.json", info)
    with guest(assets, folder) as vm:
        record = lap(vm, folder)
    require(metadata(assets) == info, "changed experiment inputs")
    runner.save(folder / "capture.json.gz", info | record)
    print(f"Captured {len(record['rows'])} Blender steps.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    acquire(args.private.resolve(), args.assets.resolve(strict=True))
