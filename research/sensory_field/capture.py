"""Externally presented key effects and one true blank per display in the Debian guest."""
import argparse
from pathlib import Path
import random

KEYS = "imcxwghry"
TRAIN = ("base", "zoom", "font")
TEST = ("move", "zoom2", "joint", "bold")
VIEWS = TRAIN + TEST


def capture(guest, output, matched=False):
    from generalization import debian
    from observatory import classroom, file_choice as bench, journal

    debian.require_branch(guest)
    meta = dict(matched=matched, snapshot=debian.lab.BASE, iso=(guest / "iso.sha256").read_text().split()[0],
                source=journal.fingerprint(Path(__file__)), views={v: debian.VIEWS[v] for v in VIEWS})
    with bench.record(guest, output, debian.lab.BLANK) as (device, _, take, tmp), \
            (output / "journal.jsonl").open("x") as log:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        rng = random.Random(731109)
        for view in VIEWS:
            debian.setup(device, view)
            blank = debian.snap(take, output, tmp)
            for key in rng.sample(KEYS + "-", len(KEYS) + 1):
                if matched:
                    device.tap(["spc"])
                before = debian.snap(take, output, tmp)
                if key != "-":
                    if matched:
                        device.tap(["ctrl", "u"])
                    device.tap([key], "demonstrator")
                after = debian.snap(take, output, tmp)
                device.tap(["ctrl", "u"])
                cleared = debian.snap(take, output, tmp)
                print(journal.compact(dict(view=view, key=key, blank=blank, frames=[before, after], cleared=cleared)),
                      file=log, flush=True)
            print(view, flush=True)
    debian.finish(output, meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--matched", action="store_true")
    args = parser.parse_args()
    capture(args.guest.resolve(), args.output.resolve(), args.matched)
