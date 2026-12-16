"""Watch the existing live owner's files without contacting or locking the guest."""

import argparse
import hashlib
import os
import time
from pathlib import Path

from baby0.state import atomic

from .archive import capture, check, layout, packet, read_file

END = 864000


def owner(source):
    # On a Btrfs subvolume the device IDs in /proc/locks and stat can differ.
    # Confirm ownership via the actual open descriptor. No test flock.
    lock = source / "run.lock"
    inode = lock.stat().st_ino
    for line in Path("/proc/locks").read_text().splitlines():
        parts = line.split()
        if (len(parts) < 6 or parts[1:4] != ["FLOCK", "ADVISORY", "WRITE"]
                or parts[5].split(":")[-1] != str(inode)):
            continue
        pid = int(parts[4])
        try:
            for fd in Path(f"/proc/{pid}/fd").iterdir():
                try:
                    if fd.samefile(lock):
                        return pid
                except FileNotFoundError:
                    continue
        except (FileNotFoundError, PermissionError):
            continue
    return None


def prefix(source, reference):
    with read_file(source / "journal.jsonl") as stream:
        left = reference["offset"]
        result = hashlib.sha256()
        while left > 0:
            chunk = stream.read(min(left, 1024 * 1024))
            check(chunk, "missing reference prefix")
            result.update(chunk)
            left -= len(chunk)
        check(result.hexdigest() == reference["journal"], "reference prefix differs")


def watch(source, root, delay=20):
    source, root = layout(source, root)
    check(not (root / str(END)).exists(), "final archive already exists")
    ref = packet(root / "36000/current.json")
    check(ref["step"] == 36000, "reference required")
    prefix(source, ref)
    session = packet(source / "session.json")
    pid = owner(source)
    last = 0

    def status(phase, step):
        atomic(root / "watch.json", {"phase": phase, "step": step, "target": END,
                                     "timestamp": int(time.time())}, durable=True)

    while True:
        current = packet(source / "current.json")
        check(current["manifest"] == ref["manifest"], "campaign identity changed")
        step = current["step"]
        check(last <= step <= END and step >= ref["step"], "invalid clock")
        active = packet(source / "session.json")
        if active["nonce"] != session["nonce"]:
            status("interrupted", step)
            return
        if step == END:
            prefix(source, ref)
            audit = capture(source, root, END)
            status("archived", audit["steps"])
            return
        if not active["running"] or not pid or owner(source) != pid:
            # Race: the final pointer can become durable between the last two reads.
            if packet(source / "current.json")["step"] == END:
                continue
            status("interrupted", step)
            return
        if step != last:
            last = step
            status("watching", step)
        time.sleep(delay)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    watch(args.source, args.root)
