"""H149. Verify both pairs of equal-length instructions and the setup recording."""
import argparse
from hashlib import sha256
from pathlib import Path

from observatory import instruction, journal
from . import context_desk as desk, cue_prepare as previous, terminal_audit as k
from .audit import require


# Full RGB document bands from the four visually inspected Mousepad views.
BANDS = {
    "Repeat the shown letter once.": "45360180ee379f2e2663ec48e8804a371337506553c997c0eb3556633377fbc4",
    "Do not type the shown letter.": "9e6ea967de6a14e0fcadc0aae73550d8140924dd1d857fa41f500d4b033a8076",
    "Type it again.": "31e7c97c74dbf463041cc9ed22ac525ec97233ac1253beda6edfbb09e6b44bb4",
    "Remain silent.": "32c096cca09ad2e948f78c472088bc583217aefbbd30d7684934b550d1d78dd1",
}


def setup(root):
    iso, bands, _, _ = previous.setup(root.parent/"H136")
    blank = k.read(root.parent/"H105/setup/meta.json")["entries"][0]["before"]
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"], meta["role"], meta["iso"], sorted(meta["devices"])) ==
            ("H149", "setup", iso, k.DEVICES) and meta["completed"] and
            meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                               ("actions.jsonl", "clock.jsonl", "guest.mp4")}, "new task archive")
    require(len(bands) == len(desk.OLD) == 16 and desk.TASKS[16:] == tuple(BANDS)
            and [len(s) for s in BANDS] == [29, 29, 14, 14], "assignment list")
    events = k.Events(folder, meta["clock"])
    last = meta["clock"]
    files = {blank+".png"}
    for i, (entry, goal) in enumerate(zip(meta["entries"], BANDS, strict=True), 16):
        start, end = entry["start"], entry["end"]
        require((entry["index"], entry["task"], entry["name"], entry["before"]) ==
                (i, goal, f"terminalH149x{i}", blank) and last <= start < end <= entry["stored"], "assignment")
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
        require(sha256(image[k.BAND]).hexdigest() == BANDS[goal], "unverified assignment pixels")
        files.add(entry["image"]+".png")
        bands.append(image[k.BAND])
    events.finish()
    require(len(set(bands)) == 20 and {p.name for p in (folder/"frames").iterdir()} == files,
            "assignment collision or untracked image")
    # As in H136, require a capture after the last completed display.
    # video() checks the separate save acknowledgement against packet time.
    camera = k.camera(folder, meta["clock"], meta["entries"][0]["start"], meta["entries"][-1]["end"])
    previous.video(folder, meta, camera, bands)
    return iso, bands, {}, camera


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    iso, bands, _, camera = setup(cli.parse_args().archive.resolve())
    print(journal.compact(dict(iso=iso, bands=len(bands), camera=camera)))
