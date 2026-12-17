"""One physical key path through a diskless Debian viewer and native full-frame receptors."""

import argparse
import importlib.util
import json
import shutil
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic_ns

from baby0 import vm as reference
from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ...affordance_lab import capture as prior, lab


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
OUT = HERE / "results"
ARCHIVE = OUT / "observations.json.gz"
KEYS = {"left": 113, "right": 114}
ACTIONS = ("wait",) + ("left",) * 3 + ("right",) * 5 + ("left",) * 2 + ("wait",)


def render_inputs(folder):
    from PIL import Image

    manifest = runner.load(folder / "manifest.json")
    require(manifest["renderer"] == "4.5.3 LTS" and manifest["engine"] == "CYCLES"
            and manifest["resolution"] == [1280, 800], "wrong rendering parameters")
    result = []
    for pose in range(-2, 3):
        filename = f"baseline_translation_{pose:+d}.png"
        match, = [r for r in manifest["images"] if r["scene"] == "baseline"
                  and r["condition"] == "translation" and r["pose"] == pose]
        require(match["png"] == filename, "wrong named pose")
        path = folder / filename
        with Image.open(path) as image:
            require(image.format == "PNG" and image.mode == "RGB" and image.size == (1280, 800),
                    "wrong render format")
            result.append({"pose": pose, "name": filename, "png": fingerprint(path),
                           "rgb": sha256(image.tobytes()).hexdigest()})
    require(len({r["rgb"] for r in result}) == 5, "duplicate camera frame")
    return result


def boot_script():
    template = (LAB / "baby0/boot.sh").read_text()
    for before, after in (
            ('install -m 0644 "$app/guest.py" ndm/guest.py', 'install -m 0444 "$app"/camera?.png ndm/'),
            ('cp /ndm/guest.py "$dest/opt/ndm/guest.py"', 'cp /ndm/camera?.png "$dest/opt/ndm/"')):
        require(template.count(before) == 1, "unexpected initrd launcher")
        template = template.replace(before, before + "\n" + after)
    return template


@contextmanager
def viewer(rendered, inputs, folder):
    """The live ISO stays read-only. Add assets to a private volatile initrd only."""
    with TemporaryDirectory(prefix="render-viewer-", dir="/tmp") as work:
        root = Path(work)
        stage = root / "model/research/baby0"
        stage.mkdir(parents=True)
        (root / "VM").mkdir()
        (root / "VM/debian13").symlink_to(LAB.parents[1] / "VM/debian13", target_is_directory=True)
        shutil.copyfile(LAB / "baby0/vm.py", stage / "vm.py")
        (stage / "boot.sh").write_text(boot_script())
        shutil.copyfile(HERE / "guest.py", stage / "guest.py")
        for index, row in enumerate(inputs):
            target = stage / f"camera{index}.png"
            shutil.copyfile(rendered / row["name"], target)
            require(fingerprint(target) == row["png"], "unstable staged input")
        spec = importlib.util.spec_from_file_location("private_display", stage / "vm.py")
        private = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(private)
        require(private.QEMU.resolve(strict=True) == reference.QEMU.resolve(strict=True), "unexpected QEMU")
        allowed = {r["rgb"] for r in inputs}

        class ExactDisplay(private.Surface):
            def snapshot(self):
                # Full-image optical interlock instead of the usual application frame.
                self.request("screendump", filename=str(self.ppm))
                raw = self.ppm.read_bytes()
                if not raw.startswith(reference.HEADER):
                    return None
                rgb = raw[len(reference.HEADER):]
                if len(rgb) != 3 * 1280 * 800 or sha256(rgb).hexdigest() not in allowed:
                    return None
                return rgb

        private.Surface = ExactDisplay
        with private.guest(folder, None, lab.desktop.ORIGIN) as vm:
            yield vm


def record(vm, folder):
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    before = lab.room.capture.Image.save(frames, lab.room.capture.stable(vm))
    rows = []
    with (folder / "journal.jsonl").open("x") as journal:
        for step, key in enumerate(ACTIONS, 1):
            require(vm.read() == before.content, "pre-action picture changed")
            reports, event = [], None
            vm.device.log = reports.append
            started = monotonic_ns()
            if key != "wait":
                vm.device.tap([key], "camera", seconds=0.025)
                event = vm.event()
                require(event == {"hardware": KEYS[key], "key": key}, "keyboard receipt mismatch")
            picture = lab.desktop.next_picture(vm, started / 1e9)
            require(picture == lab.room.capture.stable(vm), "unstable display")
            after = lab.room.capture.Image.save(frames, picture)
            rows.append({"step": step, "key": key, "event": event, "before": before.key, "after": after.key,
                         "reports": [r["values"] for r in reports if r["type"] == "keys"],
                         "elapsed_us": (monotonic_ns() - started) // 1_000})
            print(json.dumps(rows[-1], sort_keys=True), file=journal, flush=True)
            before = after
    return rows


def sources():
    files = (HERE / "PLAN.md", HERE / "guest.py", Path(__file__), Path(prior.__file__),
             Path(lab.__file__), LAB / "baby0/boot.sh", LAB / "baby0/vm.py",
             LAB / "context_desktop_loop/study.py", LAB / "observatory/rig.py",
             Path(lab.room.__file__), Path(lab.room.capture.__file__))
    return {str(p.relative_to(LAB)): fingerprint(p) for p in files}


def metadata():
    lab_metadata = prior.metadata()
    reference_metadata = runner.load(prior.ARCHIVE)
    keys = ("iso", "qemu", "sensor", "phasic", "threshold")
    require(all(lab_metadata[k] == reference_metadata[k] for k in keys),
            "different hardware or native receptor revision")
    return {k: lab_metadata[k] for k in keys} | {"sources": sources()}


def capture(rendered, folder):
    require(not ARCHIVE.exists() and not folder.is_relative_to(LAB.parent),
            "preserve archived data and store raw RGB outside the repository")
    info = metadata()
    inputs = render_inputs(rendered)
    manifest = fingerprint(rendered / "manifest.json")
    folder.mkdir(mode=0o700, parents=True)
    runner.save(folder / "sources.json", info | {"inputs": inputs, "manifest": manifest})
    with viewer(rendered, inputs, folder) as vm:
        rows = record(vm, folder)
    observed = prior.sensors(folder / "frames", rows)
    require(metadata() == info and render_inputs(rendered) == inputs
            and fingerprint(rendered / "manifest.json") == manifest, "changed experiment inputs")
    OUT.mkdir(exist_ok=True)
    runner.save(ARCHIVE, info | {"inputs": inputs, "manifest": manifest, "receipts": rows, **observed})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rendered", type=Path, required=True)
    parser.add_argument("--private", type=Path, required=True)
    options = parser.parse_args()
    capture(options.rendered.resolve(strict=True), options.private.resolve())
