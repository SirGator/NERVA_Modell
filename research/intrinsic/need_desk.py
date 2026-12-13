"""H237. Calibrate eight new assignment lines with the H223 laboratory keyboard."""
import argparse
import os
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.rig import now
from . import transfer_desk as prior
from .audit import require

old = prior.old
present = prior.present
TASKS = prior.TASKS + (
    "Type the first letter of the first folder name.",
    "Type the first letter of the full path.",
    "Type the last letter of the last folder name.",
    "Type the first word of the full path.",
    "Type the first letter of the last folder name.",
    "Type the first two letters of the full path.",
    "Type the last letter of the first folder name.",
    "Type the first three letters of the full path.",
)
FIRST = prior.FIRST
SECOND = tuple(range(34, 42))


def setup(state, folder):
    require(not folder.exists() and len(set(TASKS)) == len(TASKS) == 42,
            "preserve calibration or duplicate task")
    for task in SECOND:
        instruction.validate(TASKS[task])
    plan = journal.fingerprint(Path(__file__).with_name("H237.md"))
    source = journal.fingerprint(Path(__file__))
    iso = (state/"iso.sha256").read_text().split()[0]
    entries = []
    with bench.record(state, folder, old.name(8)) as (device, camera, take, tmp):
        devices = classroom.check_device(device.stream, state, training=False)
        screen = tmp/"screen.ppm"
        take(screen)
        initial = journal.save_frame(folder, screen)
        for task in SECOND:
            start = now()
            device.log(dict(t=start, type="document", origin="extern", values=[task]))
            present(device, TASKS[task])
            end = take(screen)
            entries.append(dict(task=task, text=TASKS[task], start=start, end=end,
                                image=journal.save_frame(folder, screen)))
            print(task, entries[-1]["image"], flush=True)
            time.sleep(.65)
    journal.store(folder/"meta.json", dict(protocol="H237", role="setup", clock=camera.start,
        devices=devices, initial=initial, entries=entries, completed=time.time(),
        iso=iso, source=source, plan=plan,
        hashes={p:journal.fingerprint(folder/p) for p in ("actions.jsonl","clock.jsonl","guest.mp4")}))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest", type=Path)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    setup(args.guest.resolve(), args.folder.resolve())
