"""Capture native Blender viewport frames through the diskless Debian harness."""

import argparse
from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
from select import select
import shutil
from tempfile import TemporaryDirectory
from time import monotonic, sleep

import numpy as np

from baby0 import vm as reference
from baby0.state import fingerprint
from baby0.vm import require

from ..debian import capture as display


HERE = Path(__file__).resolve().parent
LAB = display.LAB
ASSET_FILES = ("camera.blend", "blender.ext4", "userpref.blend")


def distinct_colors(raw):
    image = np.frombuffer(raw, dtype=np.uint8).reshape((800, 1280, 3))
    red, green, blue = image[140:600:4, 140:920:4].astype(np.int16).transpose(2, 0, 1)
    cyan = (blue > red + 30) & (green > red + 20)
    amber = (red > blue + 50) & (red > green + 20)
    return cyan, amber


def boot_script():
    template = (LAB / "baby0/boot.sh").read_text()
    edits = (
        ('install -m 0644 "$app/guest.py" ndm/guest.py',
         'install -m 0644 "$app/guest.py" "$app/viewport.py" "$app/camera.blend" "$app/userpref.blend" ndm/'),
        ('cp /ndm/guest.py "$dest/opt/ndm/guest.py"',
         'cp /ndm/guest.py /ndm/viewport.py /ndm/camera.blend /ndm/userpref.blend "$dest/opt/ndm/"\n'
         'mkdir -p "$dest/opt/nerva-blender"\n'
         'modprobe virtio_blk\n'
         'mount -t ext4 -o ro,noload,nodev,nosuid /dev/vda "$dest/opt/nerva-blender"'),
        ('-cdrom "$iso" -kernel',
         '-drive "file=$app/blender.ext4,format=raw,if=virtio,readonly=on" -cdrom "$iso" -kernel'),
        ("-accel kvm -m", "-accel kvm -cpu host -m"),
    )
    for before, after in edits:
        require(template.count(before) == 1, "unexpected Debian launcher")
        template = template.replace(before, after)
    return template


@contextmanager
def guest(assets, folder):
    with TemporaryDirectory(prefix="nerva-blender-", dir="/tmp") as work:
        root = Path(work)
        stage = root / "model/research/baby0"
        stage.mkdir(parents=True)
        (root / "VM").mkdir()
        (root / "VM/debian13").symlink_to(LAB.parents[1] / "VM/debian13", target_is_directory=True)
        for name in ("guest.py", "viewport.py"):
            shutil.copyfile(HERE / name, stage / name)
        for name in ASSET_FILES:
            (stage / name).symlink_to((assets / name).resolve(strict=True))
        (stage / "boot.sh").write_text(boot_script())
        base = (LAB / "baby0/vm.py").read_text()
        original = 'len(disks) == 1 and disks[0]["inserted"]["ro"]'
        require(base.count(original) == 1, "unexpected QEMU disk guard")
        base = base.replace(original, 'len(disks) == 2 and all(d["inserted"]["ro"] for d in disks)')
        base = base.replace('raise TimeoutError("no focused test surface")',
                            '(folder / "last-screen.ppm").write_bytes(vm.ppm.read_bytes())\n'
                            '                    raise TimeoutError("no focused test surface")')
        (stage / "vm.py").write_text(base)
        spec = importlib.util.spec_from_file_location("nerva_blender_vm", stage / "vm.py")
        private = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(private)
        require(private.QEMU.resolve(strict=True) == reference.QEMU.resolve(strict=True), "unexpected QEMU")

        class BlenderView(private.Surface):
            def snapshot(self):
                if select([self.link], [], [], 0)[0]:
                    status = self.event()
                    require(False, f"unexpected Blender message during capture: {status}")
                self.request("screendump", filename=str(self.ppm))
                data = self.ppm.read_bytes()
                if not data.startswith(reference.HEADER) or len(data) != len(reference.HEADER) + 1280 * 800 * 3:
                    return None
                raw = data[len(reference.HEADER):]
                cyan, amber = distinct_colors(raw)
                return raw if cyan.sum() >= 150 and amber.sum() >= 150 else None

        private.Surface = BlenderView
        with private.guest(folder, None, display.lab.desktop.ORIGIN) as vm:
            yield vm


def stable(vm, before=None, may_change=False):
    deadline = monotonic() + (5 if may_change else 2)
    previous, repeats = None, 0
    while monotonic() < deadline:
        frame = vm.snapshot()
        if frame is not None and (not may_change or frame != before):
            repeats = repeats + 1 if frame == previous else 1
            previous = frame
            if repeats >= 4:
                return frame
        else:
            previous, repeats = None, 0
        sleep(0.10)
    raise TimeoutError("Blender viewport did not settle")


def collect(vm, folder):
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    image = display.lab.room.capture.Image.save
    before = image(frames, stable(vm))
    pose = 0
    positions = {0: before.key}
    out = []
    with (folder / "journal.jsonl").open("x") as journal:
        for step, key in enumerate(display.ACTIONS, 1):
            require(vm.read() == before.content, "viewport changed before action")
            target = max(-2, min(2, pose + {"left": -1, "right": 1, "wait": 0}[key]))
            reports, event = [], None
            vm.device.log = reports.append
            if key != "wait":
                vm.device.tap([key], "blender-camera", seconds=0.025)
                event = vm.event()
                require(event == {"event": key.upper() + "_ARROW", "pose": target}, "Blender event mismatch")
            after = image(frames, stable(vm, before.content, may_change=pose != target))
            vm.ready()
            keys = [r["values"] for r in reports if r["type"] == "keys"]
            require(keys == ([] if key == "wait" else [[key], []]), "wrong QEMU key reports")
            prior_image = positions.setdefault(target, after.key)
            row = {"step": step, "key": key, "before": before.key, "after": after.key,
                   "before_pose": pose, "after_pose": target, "event": event, "reports": keys,
                   "repeat_exact": prior_image == after.key,
                   "effect_exact": (pose != target) == (before.key != after.key)}
            out.append(row)
            print(json.dumps(row, sort_keys=True), file=journal, flush=True)
            pose, before = target, after
    passed = len(set(positions.values())) == 5 and all(
        row["repeat_exact"] and row["effect_exact"] for row in out)
    return {"camera_positions": positions, "rows": out, "pixel_gate": passed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    folder = args.private.resolve()
    require(not folder.is_relative_to(LAB.parent), "private raw screen archive required")
    folder.mkdir(mode=0o700, parents=True)
    assets = args.assets.resolve(strict=True)
    hashes = {name: fingerprint(assets / name) for name in ASSET_FILES}
    with guest(assets, folder) as vm:
        result = collect(vm, folder)
    result["assets"] = hashes
    (folder / "complete.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print({"keys": sum(row["event"] is not None for row in result["rows"]),
           "visible": sum(row["after"] != row["before"] for row in result["rows"]),
           "positions": len(result["camera_positions"]), "pixel_gate": result["pixel_gate"]})


if __name__ == "__main__":
    main()
