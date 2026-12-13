"""H217. Prepare two unfamiliar assignments with the ordinary guest keyboard."""
import argparse
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.rig import now, request, snapshot
from .feedback_desk import TASKS as OLD, BLANK, name as earlier

TASKS = OLD + ("Show the contents of this folder now.", "Show the location of this folder now.")


def name(i):
    return earlier(i) if i < len(OLD) else f"terminalH217x{i}"


def tasks(state, folder):
    if shutil.disk_usage(state).free < 9*2**30:
        raise OSError("insufficient free disk for two guest snapshots")
    entries = []
    with bench.record(state, folder, BLANK) as (device, camera, take, tmp):
        devices = classroom.check_device(device.stream, state, training=False)
        listed = request(device.stream, "human-monitor-command", **{"command-line": "info snapshots"})
        if any((name(i) in listed) != (i < len(OLD)) for i in range(len(TASKS))):
            raise ValueError("use a copy of the H197 or later lab")
        for i in range(len(OLD), len(TASKS)):
            device.log(dict(t=now(), type="blank", origin="extern", values=[i]))
            if entries:
                snapshot(device.stream, name=BLANK)
            time.sleep(.8)
            for _ in range(2):
                device.tap(["alt", "tab"])
                time.sleep(1)
            path = tmp/"screen.ppm"
            start = take(path)
            before = journal.save_frame(folder, path)
            bench.show(device, TASKS[i])
            end = take(path)
            image = journal.save_frame(folder, path)
            device.log(dict(t=now(), type="store", origin="extern", values=[name(i)]))
            snapshot(device.stream, save=True, name=name(i))
            entries.append(dict(index=i, task=TASKS[i], name=name(i), start=start, end=end,
                                before=before, image=image, stored=now()))
            print(i, image, flush=True)
        time.sleep(.6)
    records = ("actions.jsonl", "clock.jsonl", "guest.mp4")
    journal.store(folder/"meta.json", dict(protocol="H217", role="setup", devices=devices, clock=camera.start,
                  source=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H217.md")),
                  iso=(state/"iso.sha256").read_text().split()[0], entries=entries, completed=time.time(),
                  hashes={k: journal.fingerprint(folder/k) for k in records}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest", type=Path)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    tasks(args.guest.resolve(), args.folder.resolve())
