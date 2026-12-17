"""Disposable guest, fixed physical key ports, and full-display native receptor inputs."""

import importlib.util
import shutil
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic_ns

from baby0 import vm as reference
from baby0.vm import require
from context_desktop_loop import study as desktop

from ..debian_goal_choice.saturation_live import room

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
QCODE = {"up": 111, "down": 116, "ret": 36, "esc": 9}


@contextmanager
def guest(folder):
    """Reuse the unmodified read-only ISO launcher with this fixture as guest.py."""
    with TemporaryDirectory(prefix="affordance-lab-", dir="/tmp") as work:
        root = Path(work)
        stage = root / "model/research/baby0"
        stage.mkdir(parents=True)
        (root / "VM").mkdir()
        (root / "VM/debian13").symlink_to(LAB.parents[1] / "VM/debian13", target_is_directory=True)
        for file in ("boot.sh", "vm.py"):
            shutil.copyfile(LAB / "baby0" / file, stage / file)
        shutil.copyfile(HERE / "guest.py", stage / "guest.py")
        spec = importlib.util.spec_from_file_location("isolated_reader", stage / "vm.py")
        private = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(private)
        require(private.QEMU.resolve(strict=True) == reference.QEMU.resolve(strict=True),
                "unexpected private QEMU path")
        with private.guest(folder, None, desktop.ORIGIN) as vm:
            yield vm


def tap(vm, action):
    require(action in QCODE, "unsupported key")
    vm.read()
    reports = []
    vm.device.log = reports.append
    vm.device.tap([action], "affordance", seconds=0.018)
    event = vm.event()
    require(event == {"hardware": QCODE[action], "key": action}, "incorrect hardware acknowledgment")
    return event, [r["values"] for r in reports if r["type"] == "keys"]


def measure(vm, frames, before, action):
    require(vm.read() == before.content, "pre-action image drift")
    start = monotonic_ns()
    event, reports = tap(vm, action)
    effect = desktop.next_picture(vm, start / 1e9)
    elapsed_us = (monotonic_ns() - start) // 1_000
    after = room.capture.Image.save(frames, effect)
    return after, {"action": action, "event": event, "reports": reports,
                   "before": before.key, "after": after.key, "elapsed_us": elapsed_us}
