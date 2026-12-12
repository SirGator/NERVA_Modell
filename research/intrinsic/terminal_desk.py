"""H105 lab setup. Each snapshot holds a written, saved task and an empty terminal."""
import argparse
import json
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.rig import now, request, snapshot

TASKS = (
    "List the files in this folder.",
    "Show the path to this folder.",
    "Display the entries here.",
    "Display the location here.",
    "What is inside this directory.",
    "What is the path of this directory.",
)
BLANK = "sentenceReady"


def name(index):
    return f"terminalH105x{index}"


def tasks(state, folder):
    if shutil.disk_usage(state).free < (len(TASKS)*2+5)*2**30:
        raise OSError("insufficient free disk for guest snapshots")
    entries = []
    with bench.record(state, folder, BLANK) as (device, camera, take, tmp):
        devices = classroom.check_device(device.stream, state, training=False)
        listed = request(device.stream, "human-monitor-command", **{"command-line": "info snapshots"})
        if any(name(i) in listed for i in range(len(TASKS))):
            raise ValueError("use a new guest copy")
        for i, task in enumerate(TASKS):
            device.log(dict(t=now(), type="blank", origin="extern", values=[i]))
            if i:
                snapshot(device.stream, name=BLANK)
            time.sleep(.8)
            for _ in range(2):
                device.tap(["alt", "tab"])
                time.sleep(1)
            path = tmp/"screen.ppm"
            start = take(path)
            before = journal.save_frame(folder, path)
            bench.show(device, task)
            end = take(path)
            after = journal.save_frame(folder, path)
            device.log(dict(t=now(), type="store", origin="extern", values=[name(i)]))
            snapshot(device.stream, save=True, name=name(i))
            entries.append(dict(index=i, task=task, name=name(i), start=start, end=end,
                                before=before, image=after, stored=now()))
            print(i, after, flush=True)
    records = ("actions.jsonl", "clock.jsonl", "guest.mp4")
    journal.store(folder/"meta.json", dict(protocol="H105", role="setup", devices=devices, clock=camera.start,
                  iso=(state/"iso.sha256").read_text().split()[0], entries=entries, completed=time.time(),
                  hashes={k: journal.fingerprint(folder/k) for k in records}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest", type=Path)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    tasks(args.guest.resolve(), args.folder.resolve())
