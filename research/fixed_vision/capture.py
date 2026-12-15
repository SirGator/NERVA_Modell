"""Fresh Debian renditions in a disposable, offline, optically checked LR-0078 branch."""

import argparse
import os
import random
import time
from pathlib import Path

from observatory import classroom, file_choice, journal, rig
from selective_vm.capture import PAIRS, debian, offline

MOVE = (-13, 7)
VIEWS = ("shift", "one", "two", "zoom4", "font")
SETTINGS = {v: (MOVE, 4 if v == "zoom4" else 0, None) for v in VIEWS}
SETTINGS["font"] = ((0, 0), 0, "regular")
TAIL = {"one": " q", "two": " qs"}


def order(family):
    rng = random.Random(790000 + family)
    return [(v, key + TAIL.get(v, "")) for v in VIEWS for key in rng.sample(PAIRS[family], 2)]


def setup(device, view):
    if view == "font":
        debian.setup(device, "font")
    else:
        rig.snapshot(device.stream, name=debian.lab.BASE)
        time.sleep(0.65)
        debian.views.transform(device, "move", MOVE)
        for _ in range(SETTINGS[view][1]):
            debian.views.transform(device, "zoom", (0, 0))
        debian.views.move(device, 1210, 680)
        time.sleep(0.65)


def capture(root):
    os.umask(0o077)
    root.mkdir(exist_ok=False, parents=True)
    blanks = {}
    with offline(root) as guest:
        for family in PAIRS:
            folder = root / str(family)
            meta = {
                "snapshot": debian.lab.BASE,
                "iso": (guest / "iso.sha256").read_text().split()[0],
                "views": SETTINGS,
                "source": journal.fingerprint(Path(__file__)),
                "driver": journal.fingerprint(Path(debian.__file__)),
                "seed": 790000 + family,
            }
            with (
                file_choice.record(guest, folder, debian.lab.BASE) as (device, _, take, temp),
                (folder / "journal.jsonl").open("x") as log,
            ):
                meta["devices"] = classroom.check_device(device.stream, guest, training=False)
                prior = None
                for view, item in order(family):
                    if view != prior and view not in TAIL:
                        setup(device, view)
                    prior = view
                    frames = debian.stimulus(device, lambda: debian.snap(take, folder, temp), item)
                    if frames[0] != blanks.setdefault(view, frames[0]) or frames[0] == frames[1]:
                        raise ValueError(f"unmatched blank or missing effect {family}/{view}")
                    print(journal.compact({"view": view, "item": item, "frames": frames}), file=log, flush=True)
                print("captured", family, flush=True)
            debian.finish(folder, meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    capture(parser.parse_args().folder.resolve())
