"""H217. Verify the two new GUI documents against earlier task bands."""
from pathlib import Path

import numpy as np

from observatory import instruction, journal
from .audit import require
from . import feedback_prepare as previous, anticipation_desk as desk, terminal_audit as k
from .terminal_audit import read


def setup(root):
    iso, bands, masks, _ = previous.setup(root.parent/"H197")
    blank = read(root.parent/"H105/setup/meta.json")["entries"][0]["before"]
    folder = root/"setup"
    meta = read(folder/"meta.json")
    require((meta["protocol"], meta["role"], meta["iso"], sorted(meta["devices"])) ==
            ("H217", "setup", iso, k.DEVICES) and meta["completed"] and
            meta["source"] == journal.fingerprint(Path(desk.__file__)) and
            meta["plan"] == journal.fingerprint(Path(__file__).with_name("H217.md")) and
            meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                               ("actions.jsonl", "clock.jsonl", "guest.mp4")}, "new task archive")
    events = k.Events(folder, meta["clock"])
    last = meta["clock"]
    for i, (entry, goal) in enumerate(zip(meta["entries"], desk.TASKS[16:], strict=True), 16):
        start, end = entry["start"], entry["end"]
        require((entry["index"], entry["task"], entry["name"], entry["before"]) ==
                (i, goal, f"terminalH217x{i}", blank) and last <= start < end <= entry["stored"], "assignment")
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
    require(len(set(bands)) == 18, "assignment collision")
    a, b = (np.frombuffer(band, np.uint8) for band in bands[16:])
    mask = np.zeros((800, 1280), dtype=bool)
    mask[80:135] = (a != b).reshape(55, 1280, 3).any(axis=2)
    dx = int(np.where(mask)[1].min()) - int(np.where(masks[8])[1].min())
    require(dx == 0 and np.array_equal(mask, np.roll(masks[8], dx, axis=1)), "changed word shape")
    masks[16] = mask
    camera = k.camera(folder, meta["clock"], meta["entries"][0]["start"], meta["entries"][-1]["end"])
    final = k.h.lines(folder/"clock.jsonl")[-1]
    require(last < meta["clock"]+camera["frames"]*100_000 and last < final["captured"]+100_000,
            "snapshot outside last video frame")
    camera.update(ack_after_last_capture_us=last-final["captured"], shift=dx, word=int(mask.sum()))
    return iso, bands, masks, camera
