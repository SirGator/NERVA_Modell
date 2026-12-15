"""Record unsent key strikes in an isolated branch of the Debian laboratory."""
import argparse
from pathlib import Path
import random

KEYS = "imcxhr"
VIEWS = ("base", "move", "zoom", "font", "joint", "zoom2")


def capture(guest, folder, matched=False):
    from observatory import classroom, file_choice as bench, journal
    from generalization import debian

    debian.require_branch(guest)
    meta = dict(matched=matched, snapshot=debian.lab.BASE, iso=(guest / "iso.sha256").read_text().split()[0],
                source=journal.fingerprint(Path(__file__)), views={v: debian.VIEWS[v] for v in VIEWS})
    with bench.record(guest, folder, debian.lab.BLANK) as (device, _, take, tmp), \
            (folder / "journal.jsonl").open("x") as log:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        rng = random.Random(12731)
        for view in VIEWS:
            debian.setup(device, view)
            for key in rng.sample(KEYS + "-", len(KEYS) + 1):
                if matched:
                    device.tap(["spc"])
                before = debian.snap(take, folder, tmp)
                if key != "-":
                    if matched:
                        device.tap(["ctrl", "u"])
                    device.tap([key], "demonstrator")
                after = debian.snap(take, folder, tmp)
                device.tap(["ctrl", "u"])
                print(journal.compact(dict(view=view, key=key, frames=[before, after])),
                      file=log, flush=True)
            print(view, flush=True)
    debian.finish(folder, meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guest", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--matched", action="store_true")
    args = parser.parse_args()
    capture(args.guest.resolve(), args.folder.resolve(), args.matched)
