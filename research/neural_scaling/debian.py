"""E08/E10. Four physical recording sessions in a private offline Debian branch."""

import argparse
import json
import random
from pathlib import Path
from tempfile import TemporaryDirectory

from generalization import native
from observatory import journal
from sensory_field.inputs import BINARY

from .runner import digest, save

COHORTS = {71: "abdenf", 72: "jkloqs", 73: "ptuvz2", 74: "345678"}
VIEWS = ("base", "zoom", "move", "joint", "bold")


def capture(guest, root):
    from generalization import debian
    from observatory import classroom
    from observatory import file_choice as bench

    debian.require_branch(guest)
    for family, chars in COHORTS.items():
        folder = root / str(family)
        meta = {
            "snapshot": debian.lab.BASE,
            "iso": (guest / "iso.sha256").read_text().split()[0],
            "views": {v: debian.VIEWS[v] for v in VIEWS},
            "source": journal.fingerprint(Path(__file__)),
        }
        with (
            bench.record(guest, folder, debian.lab.BLANK) as (device, _, take, tmp),
            (folder / "journal.jsonl").open("x") as log,
        ):
            meta["devices"] = classroom.check_device(device.stream, guest, training=False)
            rng = random.Random(74100 + family)
            for view in VIEWS:
                debian.setup(device, view)
                items = list(chars)
                if view == "move":
                    items += [
                        chars[0:2],
                        chars[2:4],
                        chars[0] + " ",
                        " " + chars[1],
                        chars[2] + " ",
                        " " + chars[3],
                    ]
                for item in rng.sample(items, len(items)):
                    frames = debian.stimulus(
                        device, lambda folder=folder: debian.snap(take, folder, tmp), item
                    )
                    print(
                        journal.compact({"view": view, "item": item, "frames": frames}),
                        file=log,
                        flush=True,
                    )
                print(family, view, flush=True)
        debian.finish(folder, meta)


def extract(root):
    from generalization import debian

    bank, meta = {}, {}
    for family, chars in COHORTS.items():
        folder = root / str(family)
        records = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
        meta[str(family)] = {"recording": debian.verify(folder), "trials": records}
        order = [(v, k) for k in chars for v in VIEWS] + [
            ("move", s)
            for s in [
                chars[0:2],
                chars[2:4],
                chars[0] + " ",
                " " + chars[1],
                chars[2] + " ",
                " " + chars[3],
            ]
        ]
        frames = {(r["view"], r["item"]): r["frames"] for r in records}
        if len(records) != len(order) or set(frames) != set(order):
            raise ValueError("incomplete recording")
        with TemporaryDirectory() as work, native.process(BINARY, folder, Path(work)) as send:
            packets = []
            for view, item in order:
                row = send("encode", frames=frames[view, item])
                if (row["width"], row["height"]) != (1280, 800):
                    raise ValueError("display changed")
                packet = row["stimulus"]
                if not packet["changes"]:
                    raise ValueError("missing effect")
                packets.append(packet)
            for v in VIEWS:
                group = [frames[v, k] for w, k in order if w == v]
                if len({a for a, _ in group}) != (2 if v == "move" else 1) or len(
                    {b for _, b in group}
                ) != len(group):
                    raise ValueError(f"unstable cursor or duplicated effect {family} {v}")
            bank[str(family)] = packets
    save(root / "evidence.json.gz", meta)
    save(root / "bank.json.gz", bank)
    print("bank", digest(bank))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--capture", type=Path)
    args = parser.parse_args()
    if args.capture:
        capture(args.capture.resolve(), args.folder.resolve())
    extract(args.folder.resolve())
