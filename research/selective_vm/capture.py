"""Fresh LR-0078 Debian stimuli, exclusively in a private copy of the lab template."""

import argparse
import fcntl
import json
import os
import random
import subprocess
import time
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from generalization import debian
from neural_scaling.runner import load
from observatory import classroom, file_choice, journal, rig

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
VM = LAB.parents[1] / "VM/debian13"
ARCHIVE = LAB / "neural_scaling/results"
PAIRS = {81: "cx", 82: "gy", 83: "hm", 84: "ir", 85: "w0", 86: "19"}
VIEWS = ("base", "zoom", "move")


def references():
    recordings = load(ARCHIVE / "evidence.json.gz")
    refs = {}
    for view in VIEWS:
        (refs[view],) = {
            r["frames"][0]
            for s in recordings.values()
            for r in s["trials"]
            if r["view"] == view and len(r["item"]) == 1
        }
    return refs, recordings["71"]["recording"]


def clone(directory):
    template = VM / "beobachtung-h277-ready"
    debian.require_branch(directory)
    _, recording = references()
    if template.is_symlink() or (template / "nerva-state.json").exists():
        raise ValueError("not a clean lab template")
    names = ("machine.qcow2", "vmlinuz", "initrd", "iso.sha256")
    with (template / "machine.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for name in names:
            src = template / name
            if src.is_symlink() or not src.is_file():
                raise ValueError("unexpected template file")
        if (template / "iso.sha256").read_text().split()[0] != recording["iso"]:
            raise ValueError("lab ISO changed")
        subprocess.run(
            ["cp", "--reflink=always", "--", *(template / n for n in names), directory], check=True
        )
    if os.path.samefile(template / "machine.qcow2", directory / "machine.qcow2"):
        raise ValueError("no independent image")
    tools = VM / "tools/usr"
    env = dict(os.environ, LD_LIBRARY_PATH=str(tools / "lib"), QEMU_MODULE_DIR=str(tools / "lib/qemu"))
    info = json.loads(
        subprocess.check_output(
            [tools / "bin/qemu-img", "info", "--output=json", directory / "machine.qcow2"], env=env
        )
    )
    if (
        info["format"] != "qcow2"
        or "backing-filename" in info
        or info.get("dirty-flag")
        or recording["snapshot"] != debian.lab.BASE
        or debian.lab.BASE not in {s["name"] for s in info["snapshots"]}
    ):
        raise ValueError("unexpected disk or snapshot")


def preflight(guest):
    """Match the known empty lab desktop before recording any video or stimuli."""
    refs, _ = references()
    with rig.session(guest / "qmp.sock", timeout=120) as stream, TemporaryDirectory() as tmp:
        classroom.check_device(stream, guest, training=False)
        device = rig.Device(stream, lambda _: None)
        debian.setup(device, "base")
        device.tap(["spc"], seconds=0.035)
        time.sleep(0.2)
        ppm = Path(tmp) / "blank.ppm"
        rig.request(stream, "screendump", filename=str(ppm))
        with Image.open(ppm) as image:
            if (
                image.mode != "RGB"
                or image.size != (1280, 800)
                or sha256(b"1280,800:" + image.tobytes()).hexdigest() != refs["base"]
            ):
                raise RuntimeError("unapproved desktop, no recording")
        device.tap(["ctrl", "u"])
        device.release()


@contextmanager
def offline(root):
    (iso,) = VM.glob("debian-live-*.iso")
    with TemporaryDirectory(prefix="generalisation-", dir=VM) as tmp, (root / "qemu.log").open("xb") as log:
        guest = Path(tmp)
        clone(guest)
        process = subprocess.Popen(
            ["bash", LAB / "observatory/guest.sh", iso, guest],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
        try:
            for _ in range(1200):
                if process.poll() is not None:
                    raise RuntimeError("lab process stopped, see qemu.log")
                if all((guest / name).is_socket() for name in ("qmp.sock", "record.sock")):
                    break
                time.sleep(0.1)
            else:
                raise TimeoutError("no lab sockets")
            time.sleep(0.5)
            preflight(guest)
            yield guest
        finally:
            # This child was started in our own private temporary directory.
            # No access to sockets of existing guests.
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=60)


def capture(root):
    os.umask(0o077)
    root.mkdir(exist_ok=False, parents=True)
    refs, _ = references()
    with offline(root) as guest:
        for family, pair in PAIRS.items():
            folder = root / str(family)
            meta = {
                "snapshot": debian.lab.BASE,
                "iso": (guest / "iso.sha256").read_text().split()[0],
                "views": {v: debian.VIEWS[v] for v in VIEWS},
                "source": journal.fingerprint(Path(__file__)),
                "driver": journal.fingerprint(Path(debian.__file__)),
                "seed": 780000 + family,
            }
            rng = random.Random(meta["seed"])
            with (
                file_choice.record(guest, folder, debian.lab.BASE) as (device, _, take, temp),
                (folder / "journal.jsonl").open("x") as log,
            ):
                meta["devices"] = classroom.check_device(device.stream, guest, training=False)
                for view in VIEWS:
                    debian.setup(device, view)
                    for key in rng.sample(pair, len(pair)):

                        def snap(folder=folder, take=take, temp=temp):
                            return debian.snap(take, folder, temp)

                        frames = debian.stimulus(device, snap, key)
                        if frames[0] != refs[view] or frames[0] == frames[1]:
                            raise ValueError(f"unmatched blank or missing effect {family}/{view}")
                        print(
                            journal.compact({"view": view, "item": key, "frames": frames}),
                            file=log,
                            flush=True,
                        )
                    print(family, view, flush=True)
            debian.finish(folder, meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    capture(parser.parse_args().folder.resolve())
