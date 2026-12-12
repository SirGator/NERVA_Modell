"""E7. Prepare terminal windows through Thunar on a disposable English Xfce desktop."""
import argparse
import os
from pathlib import Path
import time

from observatory import journal
from observatory.rig import Device, now, request, session, snapshot


def arrange(device, directory):
    def tap(*keys, delay=0.18):
        device.tap(list(keys))
        time.sleep(delay)
    # The input below is a folder name in Thunar's location bar.
    device.launch("thunar")
    tap("ctrl", "l")
    for key in ["slash", *directory]:
        tap(key)
    tap("ret", delay=1)
    # Both locations are read-only to the live user. File > Open Terminal Here.
    tap("alt", "f")
    tap("down")
    tap("down")
    tap("ret", delay=1.5)
    tap("f11", delay=0.6)
    for _ in range(10):
        tap("ctrl", "shift", "equal")
    time.sleep(0.8)


def prepare(state, folder, directory, save=False):
    if directory not in ("usr","var"):
        raise ValueError("unknown location")
    os.umask(0o077)
    folder.mkdir(parents=True,exist_ok=True)
    tag = "eSeven"+directory.title()
    path = folder/(directory+".ppm")
    with session(state/"qmp.sock",timeout=900) as stream:
        existing = request(stream,"human-monitor-command",**{"command-line":"info snapshots"})
        if tag in existing.split():
            raise ValueError("snapshot already exists")
        if not save:
            with (folder/(directory+".jsonl")).open("x") as log:
                snapshot(stream, name="large")
                print(journal.compact(dict(t=now(),snapshot="large")),file=log)
                device = Device(stream, lambda event: print(journal.compact(event),file=log,flush=True))
                arrange(device,directory)
                request(stream,"screendump",filename=str(path))
                print(journal.compact(dict(t=now(),image=journal.fingerprint(path))),file=log)
        else:
            # Only save after viewing the prepared GUI. Verify that it did not move.
            current = folder/(directory+"-checked.ppm")
            request(stream,"screendump",filename=str(current))
            if journal.fingerprint(path) != journal.fingerprint(current):
                raise ValueError("prepared display changed")
            snapshot(stream,save=True,name=tag)
            print(tag, journal.fingerprint(current))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("directory",choices=("usr","var"))
    parser.add_argument("--save",action="store_true")
    args = parser.parse_args()
    prepare(args.state.resolve(),args.folder.resolve(),args.directory,args.save)
