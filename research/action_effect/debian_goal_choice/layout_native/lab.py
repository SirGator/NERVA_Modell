"""Private Debian surface with guest-side keyboard layout and real HID actions."""

import importlib.util
import shutil
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep

from baby0 import vm as reference
from baby0.vm import require

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
BASE = LAB / "baby0"
QCODE = {"a": 38, "b": 56}


def guest_source():
    """Keep the original drawing and GTK text handling, replace only telemetry/setup."""
    source = (BASE / "guest.py").read_text()
    hook = (HERE / "guest_layout.py").read_text()
    changes = (
        ("def main():", hook + "\n\ndef main():"),
        ('''                    elif line.startswith(b"+") and line.isascii() and letters(line[1:].decode("ascii")):
                        self.record(self.toys.letter(line[1:].decode("ascii")))''',
         '''                    elif line in (b"!0", b"!1"):
                        try:
                            if not hasattr(self, "layout"):
                                self.layout = Layout()
                            self.record(self.layout.select(line == b"!1"))
                        except Exception as exc:
                            self.record({"layout_error": type(exc).__name__})'''),
        ("self.record(self.toys.press(chr(event.keyval)))",
         'self.record({**self.toys.press(chr(event.keyval)), "hardware": int(event.hardware_keycode)})'),
    )
    for old, new in changes:
        require(source.count(old) == 1, "unexpected guest source")
        source = source.replace(old, new)
    compile(source, "guest.py", "exec")
    return source


@contextmanager
def guest(folder, restore, xy):
    """Reuse the original launcher in a separate directory, never a live guest or disk."""
    require(restore is None, "layout probe requires a fresh offline guest")
    with TemporaryDirectory(prefix="layout-lab-", dir="/tmp") as work:
        root = Path(work)
        stage = root / "model/research/baby0"
        stage.mkdir(parents=True)
        (root / "VM").mkdir()
        (root / "VM/debian13").symlink_to(LAB.parents[1] / "VM/debian13", target_is_directory=True)
        for file in ("boot.sh", "vm.py"):
            shutil.copyfile(BASE / file, stage / file)
        (stage / "guest.py").write_text(guest_source())
        spec = importlib.util.spec_from_file_location("private_layout_room", stage / "vm.py")
        private = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(private)
        require(private.QEMU.resolve(strict=True) == reference.QEMU.resolve(strict=True),
                "unexpected private QEMU path")
        with private.guest(folder, None, xy) as vm:
            yield vm


def set_layout(vm, swapped):
    """Request only a fixed X11 keymap switch. No text passes over this channel."""
    require(type(swapped) is bool, "boolean layout required")
    vm.read()
    vm.link.sendall(b"!1\n" if swapped else b"!0\n")
    receipt = vm.event()
    require(receipt.get("layout") == (["b", "a"] if swapped else ["a", "b"]),
            f"guest layout unavailable: {receipt}")
    sleep(0.16)
    vm.read()
    return receipt


def key(vm, action):
    """Present unmodified QEMU qcode, then read the delivered GTK key and hardware code."""
    if action == "wait":
        return vm.act("wait", "layout-check")["event"]
    require(action in QCODE, "only A/B HID or wait supported")
    vm.read()
    vm.device.tap([action], "layout-check", seconds=0.012)
    event = vm.event()
    require(set(event) == {"key", "hardware"} and event["hardware"] == QCODE[action]
            and event["key"] in QCODE, "unexpected physical key receipt")
    return {**event, "hid": action}
