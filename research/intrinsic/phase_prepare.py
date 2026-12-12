"""H131. Check the visible assignment and verified native builds before branching."""
import argparse
import os
from pathlib import Path
import shutil

import numpy as np

from observatory import instruction, journal
from .audit import require
from . import binding_prepare as previous, phase_build as build, phase_desk as desk, terminal_audit as k
from .terminal_audit import read


def setup(root):
    iso, bands, masks, _ = previous.setup(root.parent/"H128")
    blank = read(root.parent/"H105/setup/meta.json")["entries"][0]["before"]
    folder = root/"setup"
    meta = read(folder/"meta.json")
    require((meta["protocol"], meta["role"], meta["iso"], sorted(meta["devices"])) ==
            ("H131", "setup", iso, k.DEVICES) and meta["completed"] and
            meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                               ("actions.jsonl", "clock.jsonl", "guest.mp4")}, "new task archive")
    events = k.Events(folder, meta["clock"])
    last = meta["clock"]
    for i, (entry, goal) in enumerate(zip(meta["entries"], desk.TASKS[12:], strict=True), 12):
        start, end = entry["start"], entry["end"]
        require((entry["index"], entry["task"], entry["name"], entry["before"]) ==
                (i, goal, f"terminalH131x{i}", blank) and last <= start < end <= entry["stored"], "assignment")
        events.event("blank", [i], last, start)
        for _ in range(2):
            events.tap(["alt", "tab"], last, start)
        for keys in (["alt", "tab"], *instruction.keypresses(goal), ["ctrl", "s"], ["alt", "tab"]):
            events.tap(keys, start, end)
        events.event("store", [entry["name"]], end, entry["stored"])
        last = entry["stored"]
        before, image = (k.pixels(folder, entry[name]) for name in ("before", "image"))
        require(before[:k.BAND.start] == image[:k.BAND.start] and before[k.BAND.stop:] == image[k.BAND.stop:],
                "change outside document band")
        bands.append(image[k.BAND])
    events.finish()
    require(len(set(bands)) == 14, "assignment collision")
    a, b = (np.frombuffer(band, np.uint8) for band in bands[12:])
    mask = np.zeros((800, 1280), dtype=bool)
    mask[80:135] = (a != b).reshape(55, 1280, 3).any(axis=2)
    dx = int(np.where(mask)[1].min()) - int(np.where(masks[8])[1].min())
    require(0 < dx < 100 and np.array_equal(mask, np.roll(masks[8], dx, axis=1)), "changed word shape")
    masks[12] = mask
    camera = k.camera(folder, meta["clock"], meta["entries"][0]["start"], meta["entries"][-1]["end"])
    final = previous.ref.history.h.lines(folder/"clock.jsonl")[-1]
    require(last < meta["clock"]+camera["frames"]*100_000 and last < final["captured"]+100_000,
            "snapshot outside last video frame")
    camera.update(ack_after_last_capture_us=last-final["captured"], shift=dx, word=int(mask.sum()))
    return iso, bands, masks, camera


def prepare(root, binaries):
    iso, bands, _, camera = setup(root)
    record = read(binaries/"build.json")
    require(set(record["artifacts"]) == {"start.nvm"} | {
        f"{arm}/{name}" for arm in build.PROFILES for name in build.PROGRAMS}, "artifact names")
    for profile in build.PROFILES:
        src = build.hashes(build.generate(root, profile))
        require(record["records"][profile]["sources"] == src, "build provenance")
    for path, digest in record["artifacts"].items():
        target = root/path
        require(not target.exists() and journal.fingerprint(binaries/path) == digest, "artifact identity")
        target.parent.mkdir(exist_ok=True)
        shutil.copy2(binaries/path, target)
    record.update(training=journal.fingerprint(root.parent/"H128/train/meta.json"),
                  setup=journal.fingerprint(root/"setup/meta.json"),
                  preparation={f: journal.fingerprint(Path(__file__).with_name(f))
                               for f in ("phase_prepare.py", "phase_desk.py")})
    journal.store(root/"study.json", record)
    require(build.verify(root) == record, "copy")
    print(camera, iso, len(bands), record["parent"])


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("binaries", type=Path)
    args = cli.parse_args()
    prepare(args.archive.resolve(), args.binaries.resolve())
