"""Physical stimulus delivery and lossless full-frame capture in a private Debian branch."""
import argparse
from pathlib import Path
import random
import time

from intrinsic import debian_development as lab, debian_views as views
from observatory import classroom, file_choice as bench, journal
from observatory.rig import snapshot

# The same display, motor timing and alphabet are used in each condition.
ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"
VIEWS = {
    "base": (0, 0, None, 0),
    "move": (-63, -32, None, 0),
    "zoom": (0, 0, None, 1),
    "font": (0, 0, "regular", 0),
    "move_zoom": (41, -37, None, 1),
    "move_font": (-27, 21, "regular", 0),
    "joint": (19, -46, "regular", 1),
    "bold": (-36, -22, "bold", 0),
    "zoom2": (-54, -42, None, 2),
}


def setup(device, view, cwd=None):
    """Use only the physical Xfce controls. No model is listening during setup."""
    snapshot(device.stream, name=lab.BASE)
    time.sleep(.65)
    x, y, font, scale = VIEWS[view]

    def click(a, b):
        views.move(device, a, b)
        device.click("left", "extern")
        time.sleep(.45)

    if font:
        click(285, 250)
        click(340, 443)
        time.sleep(.45)
        click(471, 115)
        click(680, 190)
        bench.write(device, "liberation mono")
        time.sleep(.4)
        click(622, 311 if font == "regular" else 368)
        click(807, 687)
        click(913, 776)
        time.sleep(.45)
    if x or y:
        views.transform(device, "move", (x, y))
    for _ in range(scale):
        views.transform(device, "zoom", (0, 0))
    views.move(device, 1210, 680)
    if cwd:
        if cwd not in ("Desktop", "Documents", "Music", "Pictures", "Downloads", "Videos", "Public", "Templates",
                       "/usr", "/home", "/usr/local", "/var"):
            raise ValueError("unexpected setup directory")
        bench.write(device, "cd " + cwd)
        device.tap(["ret"])
        time.sleep(.4)
        device.tap(["ctrl", "l"])
    time.sleep(.65)


def snap(take, folder, tmp):
    path = tmp / "frame.ppm"
    time.sleep(.14)
    take(path)
    return journal.save_frame(folder, path)


def stimulus(device, capture, text):
    # Equal travel of the block cursor in both frames. The whole display is saved.
    for _ in text:
        device.tap(["spc"], seconds=.035)
    empty = capture()
    device.tap(["ctrl", "u"])
    for key in text:
        device.tap([key if key != " " else "spc"], seconds=.035)
    shown = capture()
    device.tap(["ctrl", "u"])
    return [empty, shown]


def finish(folder, meta):
    meta["hashes"] = {p: journal.fingerprint(folder / p)
                      for p in ("actions.jsonl", "clock.jsonl", "guest.mp4", "journal.jsonl")}
    journal.store(folder / "meta.json", meta)


def verify(folder):
    import json
    meta = json.loads((folder / "meta.json").read_text())
    for name, digest in meta["hashes"].items():
        if journal.fingerprint(folder / name) != digest:
            raise ValueError(f"{name} changed")
    return meta


def capture_views(guest, folder):
    meta = dict(iso=(guest / "iso.sha256").read_text().split()[0], snapshot=lab.BASE,
                views=VIEWS, source=journal.fingerprint(Path(__file__)))
    with bench.record(guest, folder, lab.BLANK) as (device, camera, take, tmp), \
            (folder / "journal.jsonl").open("x") as log:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        rng = random.Random(711013)
        for view in VIEWS:
            setup(device, view)
            for letter in rng.sample(ALPHABET, len(ALPHABET)):
                frames = stimulus(device, lambda: snap(take, folder, tmp), letter)
                print(journal.compact(dict(view=view, letter=letter, frames=frames)), file=log, flush=True)
            print(view, flush=True)
    finish(folder, meta)


def require_branch(guest):
    if (guest / "nerva-state.json").exists() or not guest.name.startswith("generalisation-"):
        raise ValueError("use a dedicated generalisation-* copy of the offline snapshot")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guest", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    require_branch(args.guest)
    capture_views(args.guest.resolve(), args.folder.resolve())
