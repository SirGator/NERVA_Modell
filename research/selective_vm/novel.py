"""LR-0078 supplementary acquisition, larger terminal glyphs at previously unused offsets."""

import argparse
import os
import random
import time
from pathlib import Path

from observatory import classroom, file_choice, journal, rig

from .capture import PAIRS, VIEWS, debian, offline

SETTINGS = {"base": (-7, 11, None, 2), "zoom": (-7, 11, None, 3), "move": (-70, -21, None, 2)}


def setup(device, view):
    rig.snapshot(device.stream, name=debian.lab.BASE)
    time.sleep(0.65)
    x, y, _, level = SETTINGS[view]
    debian.views.transform(device, "move", (x, y))
    for _ in range(level):
        debian.views.transform(device, "zoom", (0, 0))
    debian.views.move(device, 1210, 680)
    time.sleep(0.65)


def capture(root):
    os.umask(0o077)
    root.mkdir(exist_ok=False, parents=True)
    blanks = {}
    with offline(root) as guest:
        for family, pair in PAIRS.items():
            folder = root / str(family)
            meta = {
                "snapshot": debian.lab.BASE,
                "iso": (guest / "iso.sha256").read_text().split()[0],
                "views": SETTINGS,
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
                    setup(device, view)
                    for key in rng.sample(pair, len(pair)):

                        def snap(folder=folder, take=take, temp=temp):
                            return debian.snap(take, folder, temp)

                        frames = debian.stimulus(device, snap, key)
                        if frames[0] != blanks.setdefault(view, frames[0]) or frames[0] == frames[1]:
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
