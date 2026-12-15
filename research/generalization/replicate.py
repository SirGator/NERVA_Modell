"""Fresh starts for both members of a comparison, including the scrollback buffer."""
import argparse
from pathlib import Path
import shutil

from observatory import classroom, file_choice as bench, journal
from . import debian
from .course import COMMANDS, PAIR, oracle, options, probe
from .native import process


def design(holdout=False):
    if holdout:
        for i, (view, before, after) in enumerate([("base", "/usr", "/usr/local"), ("move", "/home", "/var")]):
            for cue in list(COMMANDS)[::1 if i == 0 else -1]:
                yield "before", view, before, "learn", cue, "none"
                for arm in ("learn", "freeze_b"):
                    yield "after", view, after, arm, cue, "none"
        return
    for cue in COMMANDS:
        yield "before", "move", "Music", "learn", cue, "none"
        for arm in ("learn", "frozen", "freeze_b", "cut0", "cut1"):
            yield "after", "move", "Downloads", arm, cue, "none"
        for fault in ("none", "omit", "v", "j"):
            for arm in ("learn", "open"):
                yield "after", "base", "Templates", arm, cue, fault
        for arm in ("learn", "open"):
            yield "after", "zoom", "Pictures", arm, cue, "none"
    for cue in PAIR:
        for arm in ("learn", "reverse"):
            yield "after", "move", "Documents", arm, cue, "none"


def run(guest, source, folder, holdout=False):
    debian.require_branch(guest)
    original = debian.verify(source)
    if original["iso"] != (guest / "iso.sha256").read_text().split()[0]:
        raise ValueError("unmatched guest")
    meta = dict(snapshot=debian.lab.BASE, iso=original["iso"], binary=original["binary"],
                origin=journal.fingerprint(source / "meta.json"), source=journal.fingerprint(Path(__file__)),
                states=original["states"], design=list(design(holdout)))
    with bench.record(guest, folder, debian.lab.BLANK) as (device, camera, take, tmp), \
            (folder / "journal.jsonl").open("x") as log:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        for name, digest in [("observer", meta["binary"]), *((k, v["sha"]) for k, v in meta["states"].items())]:
            if journal.fingerprint(source / name) != digest:
                raise ValueError("training artifact changed")
            shutil.copy2(source / name, folder / name)
        journal.store(folder / "meta.json", meta)

        def capture():
            return debian.snap(take, folder, tmp)

        refs = {}
        for stage, view, cwd, arm, cue, fault in design(holdout):
            block = "A" if stage == "before" else "B"
            name = arm if arm in ("frozen", "freeze_b") else "learn"
            debian.setup(device, view, cwd)
            with process(folder / "observer", folder, tmp, "--load", folder / f"{block}-{name}.json",
                         *options(arm)) as send:
                row = probe(device, capture, send, cue, fault)
            if (view, cwd, cue) not in refs:
                debian.setup(device, view, cwd)
                refs[view, cwd, cue] = oracle(device, capture, cue)
            reference = refs[view, cwd, cue]
            print(journal.compact(dict(stage=stage, view=view, cwd=cwd, arm=arm,
                                       **row, reference=reference)), file=log, flush=True)
            print(stage, view, cwd, arm, cue, fault, row["sent"],
                  reference[0] == row["start"], reference[1] == row["final"], flush=True)
    debian.finish(folder, meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("guest", "source", "folder"):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    parser.add_argument("--holdout", action="store_true")
    run(**vars(parser.parse_args()))
