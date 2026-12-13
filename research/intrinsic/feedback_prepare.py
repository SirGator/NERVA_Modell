"""H197. Verify the two Print tasks and reuse the coupled H135 build without any changes."""
import argparse
import os
from pathlib import Path
import shutil

import numpy as np

from observatory import instruction, journal
from .audit import require
from . import phase_prepare as previous, local_build as build, feedback_desk as desk, terminal_audit as k
from .terminal_audit import read


def setup(root):
    iso, bands, masks, _ = previous.setup(root.parent/"H131")
    blank = read(root.parent/"H105/setup/meta.json")["entries"][0]["before"]
    folder = root/"setup"
    meta = read(folder/"meta.json")
    require((meta["protocol"], meta["role"], meta["iso"], sorted(meta["devices"])) ==
            ("H197", "setup", iso, k.DEVICES) and meta["completed"] and
            meta["source"] == journal.fingerprint(Path(desk.__file__)) and
            meta["plan"] == journal.fingerprint(Path(__file__).with_name("H197.md")) and
            meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                               ("actions.jsonl", "clock.jsonl", "guest.mp4")}, "new task archive")
    events = k.Events(folder, meta["clock"])
    last = meta["clock"]
    for i, (entry, goal) in enumerate(zip(meta["entries"], desk.TASKS[14:], strict=True), 14):
        start, end = entry["start"], entry["end"]
        require((entry["index"], entry["task"], entry["name"], entry["before"]) ==
                (i, goal, f"terminalH197x{i}", blank) and last <= start < end <= entry["stored"], "assignment")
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
    require(len(set(bands)) == 16, "assignment collision")
    a, b = (np.frombuffer(band, np.uint8) for band in bands[14:])
    mask = np.zeros((800, 1280), dtype=bool)
    mask[80:135] = (a != b).reshape(55, 1280, 3).any(axis=2)
    dx = int(np.where(mask)[1].min()) - int(np.where(masks[8])[1].min())
    require(0 < dx < 100 and np.array_equal(mask, np.roll(masks[8], dx, axis=1)), "changed word shape")
    masks[14] = mask
    camera = k.camera(folder, meta["clock"], meta["entries"][0]["start"], meta["entries"][-1]["end"])
    final = k.h.lines(folder/"clock.jsonl")[-1]
    require(last < meta["clock"]+camera["frames"]*100_000 and last < final["captured"]+100_000,
            "snapshot outside last video frame")
    camera.update(ack_after_last_capture_us=last-final["captured"], shift=dx, word=int(mask.sum()))
    return iso, bands, masks, camera


FILES = ("start.nvm","coupled/balanced","coupled/hold")
SOURCES = ("H197.md","feedback_desk.py","feedback_prepare.py","feedback_study.py","local_study.py",
           "local_build.py","terminal_study.py","exposure.py","hundred.py","../examples/hundred/reentry.rs")


def record(root):
    origin = root.parent/"H135"
    h135 = build.verify(origin)
    iso,_,_,_ = setup(root)
    return dict(study="H197",iso=iso,parent=h135["parent"],dims=h135["dims"],
                setup=journal.fingerprint(root/"setup/meta.json"),reference=journal.fingerprint(origin/"study.json"),
                sources={p:journal.fingerprint(Path(__file__).parent/p) for p in SOURCES},
                artifacts={p:h135["artifacts"][p] for p in FILES})


def verify(root):
    study = read(root/"study.json")
    require(study==record(root) and all(journal.fingerprint(root/p)==h for p,h in study["artifacts"].items()),
            "H197 origin or code changed")
    return study


def prepare(root):
    study = record(root)
    require(not (root/"study.json").exists() and not any((root/p).exists() for p in FILES),"preserve study")
    for p in FILES:
        (root/p).parent.mkdir(exist_ok=True)
        shutil.copy2(root.parent/"H135"/p,root/p)
    journal.store(root/"study.json",study)
    verify(root)
    print("prepared",study["parent"]["tick"],study["artifacts"])


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    prepare(cli.parse_args().archive.resolve())
