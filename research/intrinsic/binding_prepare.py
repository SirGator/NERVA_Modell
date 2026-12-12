"""H128. Check the visible task sheets and seal copies of H124 artifacts without rebuilding."""
import argparse
import os
from pathlib import Path
import shutil

import numpy as np

from observatory import instruction, journal
from .audit import require
from . import binding_desk as desk, route_audit as ref, terminal_audit as k
from .terminal_audit import read

START = 8240
PARENT = "train/states/fast-1.nvm"
BINS = ("fast/balanced", "fast/hold")


def setup(root):
    iso, bands, masks, _ = ref.setup(root.parent/"H120")
    blank = read(root.parent/"H105/setup/meta.json")["entries"][0]["before"]
    folder = root/"setup"
    meta = read(folder/"meta.json")
    require((meta["protocol"], meta["role"], meta["iso"], sorted(meta["devices"])) ==
            ("H128", "setup", iso, k.DEVICES) and meta["completed"] and
            meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                               ("actions.jsonl", "clock.jsonl", "guest.mp4")}, "new task archive")
    events = k.Events(folder, meta["clock"])
    last = meta["clock"]
    for i, (entry, goal) in enumerate(zip(meta["entries"], desk.TASKS[10:], strict=True), 10):
        start, end = entry["start"], entry["end"]
        require((entry["index"], entry["task"], entry["name"], entry["before"]) ==
                (i, goal, f"terminalH128x{i}", blank) and last <= start < end <= entry["stored"], "assignment")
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
    require(len(set(bands)) == 12, "assignment collision")
    show_a, show_b, give_a, give_b = (np.frombuffer(b, np.uint8).reshape(55, 1280, 3) for b in bands[8:12])
    mask = (give_a != give_b).any(axis=2)
    prefix = (show_a != give_a).any(axis=2)
    require(np.array_equal(mask, masks[8][80:135]) and np.array_equal(prefix, (show_b != give_b).any(axis=2))
            and np.where(prefix)[1].max() < np.where(mask)[1].min(), "changed location or overlap")
    masks[10] = masks[8]
    camera = k.camera(folder, meta["clock"], meta["entries"][0]["start"], meta["entries"][-1]["end"])
    final = ref.history.h.lines(folder/"clock.jsonl")[-1]
    require(last < meta["clock"]+camera["frames"]*100_000 and last < final["captured"]+100_000,
            "snapshot outside last video frame")
    camera.update(ack_after_last_capture_us=last-final["captured"], prefix=int(prefix.sum()), word=int(mask.sum()))
    return iso, bands, masks, camera


def identity(root):
    original = root.parent/"H124"
    source, audit = read(original/"study.json"), read(original/"train/audit.json")
    start = audit["endpoints"][PARENT]
    require(source["study"] == "H124" and source["rates"]["fast"] == 1 and audit["replayed"]
            and audit["manifest_sha256"] == journal.fingerprint(original/"train/meta.json")
            and read(original/"train/meta.json")["study"] == journal.fingerprint(original/"study.json")
            and start["tick"] == START and start["sha256"] == journal.fingerprint(original/PARENT),
            "H124 origin")
    artifacts = {p: source["artifacts"][p] for p in BINS}
    require(all(journal.fingerprint(original/p) == digest for p, digest in artifacts.items()), "H124 binaries")
    artifacts["start.nvm"] = start["sha256"]
    here = Path(__file__).parent
    return dict(study="H128", rate=1, dims=source["dims"], parent=start, artifacts=artifacts,
                source=journal.fingerprint(original/"study.json"), training=audit["manifest_sha256"],
                setup=journal.fingerprint(root/"setup/meta.json"),
                sources={p: journal.fingerprint(here/p) for p in ("binding_desk.py", "binding_prepare.py", "H128.md")})


def verify(root):
    record = read(root/"study.json")
    require(record == identity(root) and all(journal.fingerprint(root/p) == sha
            for p, sha in record["artifacts"].items()), "H128 study identity")
    return record


def prepare(root):
    iso, bands, _, camera = setup(root)
    record = identity(root)
    (root/"fast").mkdir()
    for path in record["artifacts"]:
        shutil.copy2(root.parent/"H124"/(PARENT if path == "start.nvm" else path), root/path)
    journal.store(root/"study.json", record)
    require(verify(root) == record, "copy")
    print(camera, iso, len(bands), record["parent"])


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    prepare(cli.parse_args().archive.resolve())
