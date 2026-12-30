"""Resume a scheduled, task-free Debian guest from a paired native checkpoint.

One local owner. No networking, no host shares, no tasks. Stop at a saved boundary
by placing STOP in the output directory. Incomplete attempts are never resumed.
"""

import argparse
import fcntl
import math
import os
import shutil
import socket
import struct
import subprocess
import time
from pathlib import Path

from . import journal, live, open_dynamics, open_sync
from .rig import request, session

GIB = 1024**3
APPS = ("continue", "thunar", "continue", "mousepad", "thunar", "continue")


def lineage(folder, *, transfer=False):
    meta = journal.validated(folder)
    journal.native_input(folder, meta)
    if (
        (not meta.get("snapshot") and not (transfer and meta.get("recovery", {}).get("model_only")))
        or meta.get("stop")
        or meta.get("task")
        or meta.get("document")
        or meta.get("social")
        or not meta.get("display_awake")
        or meta.get("protocol")
        or not meta["config"]["plastic"]
        or not meta["config"]["verify"]
        or meta["mode"] != "desktop-peak"
    ):
        raise ValueError("expected a sealed, task-free, learning desktop run")
    return meta


def next_block(root, source, *, transfer=False):
    parent = source
    meta = lineage(parent, transfer=transfer)
    for i in range(1, 1_000_000):
        folder = root / f"segment-{i:04d}"
        if not folder.exists():
            return folder, parent, meta
        current = lineage(folder)
        journal.validate_transfer(current, meta)
        if bool(current.get("new_environment")) != (transfer and i == 1):
            raise ValueError("unexpected transfer")
        if (
            current["parent"] != str(parent)
            or current["parent_hash"] != journal.fingerprint(parent / "meta.json")
            or (current["native"]["offset"] != meta["native"]["offset"] + current["observations"])
            or any(
                current.get(k) != meta.get(k)
                for k in ("iso", "display_awake", "config", "binary", "mode")
            )
        ):
            raise ValueError("discontinuous lineage")
        parent, meta = folder, current
    raise ValueError("segment limit exceeded")


def command(state, folder, parent, steps, delay, *, transfer=False, marker=None):
    if transfer and not marker:
        raise ValueError("a transfer needs a guarded desktop")
    return [
        str(state),
        str(folder),
        "--mode",
        "desktop-peak",
        "--carry-model" if transfer else "--resume",
        str(parent),
        "--steps",
        str(steps),
        "--delay",
        str(delay),
        "--checkpoint",
        "--rest-phase",
        "2",
        "--apps",
        *APPS,
        *(["--return-guest-marker", *marker] if marker else []),
    ]


def space(root, state):
    # Include the disk that holds the live snapshots as well as filmed observations.
    used = int(subprocess.check_output(["du", "-sB1", "--", root], text=True).split()[0])
    used += (state / "machine.qcow2").stat().st_blocks * 512
    return used, min(shutil.disk_usage(root).free, shutil.disk_usage(state).free)


def limit(root, offset, target, used, free, budget):
    if (root / "STOP").exists():
        return "stop_requested"
    if offset >= target:
        return "target"
    if used + 12 * GIB > budget or free < 128 * GIB:
        return "storage"
    return None


def verify_child(parent, meta, folder, windows, *, transfer=False):
    data = lineage(folder)
    journal.validate_transfer(data, meta)
    if bool(data.get("new_environment")) != transfer:
        raise ValueError("unexpected transfer")
    if (
        data["parent"] != str(parent)
        or data["parent_hash"] != journal.fingerprint(parent / "meta.json")
        or data["native"]["offset"] != meta["native"]["offset"] + windows
        or data["observations"] != windows
        or data.get("rest_phases") != [2]
        or data["apps"] != list(APPS)
        or any(
            data.get(k) != meta.get(k) for k in ("iso", "display_awake", "config", "binary", "mode")
        )
    ):
        raise ValueError("invalid guest or model continuation")
    previous = meta["native"]["last_sent"]
    blocked = meta["native"].get("last_blocked_motion")
    counts = []
    for i, row in enumerate(journal.entries(folder)):
        if (
            row["identical"] is not True
            or row["executed"] != previous
            or row.get("blocked_feedback") != blocked
            or row["end"] != (meta["native"]["offset"] + i + 1) * 50000
            or row["start"] != row["end"] - 49999
            or row["phase"] != i // data["steps"]
            or row["app"] != APPS[row["phase"]]
        ):
            raise ValueError("changed clock or feedback history")
        previous, blocked = row["sent"], row.get("blocked_motion")
        if row["phase"] == 2 and (previous or blocked is not None):
            raise ValueError("delivery during motor isolation")
        if len(counts) == row["phase"]:
            counts.append(
                {"windows": 0, "spikes": 0, "sent": 0, "formed": 0, "removed": 0, "blocked": 0}
            )
        c = counts[-1]
        c["windows"] += 1
        c["sent"] += bool(previous)
        c["blocked"] += blocked is not None
        for key in ("spikes", "formed", "removed"):
            c[key] += row[key]
    return data, counts


def owned_socket(path, pid):
    # guest.sh execs QEMU, so a pre-existing server must never receive our
    # loadvm or quit command while the new process is acquiring its lock.
    with socket.socket(socket.AF_UNIX) as probe:
        probe.settimeout(3)
        probe.connect(str(path))
        return (
            struct.unpack("3i", probe.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[0]
            == pid
        )


def start_guest(iso, state):
    script = Path(__file__).with_name("guest.sh")
    proc = subprocess.Popen(["bash", script, iso, state, "--keep-display-awake"])
    try:
        for _ in range(360):
            if proc.poll() is not None:
                raise RuntimeError("guest startup failed or VM is already owned")
            if (state / "qmp.sock").is_socket():
                try:
                    if owned_socket(state / "qmp.sock", proc.pid):
                        with session(state / "qmp.sock") as sock:
                            if request(sock, "query-status")["running"]:
                                return proc
                except (ConnectionRefusedError, FileNotFoundError):
                    pass
            time.sleep(0.5)
        raise TimeoutError("no guest monitor")
    except BaseException:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
        raise


def run(args):
    os.umask(0o077)
    root, state, iso, source = [
        p.resolve() for p in (args.output, args.state, args.iso, args.source)
    ]
    if not (state / "machine.qcow2").is_file() or not (state / "display-awake.sha256").is_file():
        raise ValueError("requires an existing paired Debian lab")
    if (
        not math.isfinite(args.delay)
        or min(args.steps, args.first_steps, args.delay, args.target, args.budget_gib) <= 0
    ):
        raise ValueError("expected positive schedule bounds")
    root.mkdir(exist_ok=True, parents=True, mode=0o700)
    with (root / "line.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        folder, parent, meta = next_block(root, source, transfer=args.transfer)
        if meta["iso"] != (state / "iso.sha256").read_text().split()[0] or (
            meta["display_awake"] != (state / "display-awake.sha256").read_text().split()[0]
        ):
            raise ValueError("wrong machine profile")
        proc = None
        try:
            while True:
                offset = meta["native"]["offset"]
                used, free = space(root, state)
                reason = limit(root, offset, args.target, used, free, args.budget_gib * GIB)
                stamp = {
                    "parent": str(parent),
                    "offset": offset,
                    "model_us": 50000 * offset,
                    "updated": time.time(),
                    "used": used,
                    "free": free,
                    "status": reason or "capturing",
                    "target": args.target,
                }
                journal.store(root / "status.json", stamp)
                if reason:
                    print(stamp, flush=True)
                    break
                if proc is None:
                    proc = start_guest(iso, state)
                steps = args.first_steps if parent == source else args.steps
                steps = min(steps, (args.target - offset + len(APPS) - 1) // len(APPS))
                transfer = args.transfer and parent == source
                argv = command(
                    state,
                    folder,
                    parent,
                    steps,
                    args.delay,
                    transfer=transfer,
                    marker=args.return_guest_marker,
                )
                journal.store(root / f"{folder.name}-command.json", argv)
                live.run(live.argument_parser().parse_args(argv))
                meta, counts = verify_child(
                    parent, meta, folder, steps * len(APPS), transfer=transfer
                )
                with (folder / "timeline.jsonl").open("x") as stream:
                    sync = open_sync.sync(folder, stream)
                journal.store(folder / "sync.json", sync)
                journal.store(folder / "dynamics.json", open_dynamics.report([folder]))
                journal.store(
                    root / f"{folder.name}-summary.json",
                    {
                        "phases": counts,
                        "offset": meta["native"]["offset"],
                        "elapsed": meta["completed"] - meta["created"],
                        "snapshot": meta["snapshot"],
                    },
                )
                print(folder.name, meta["native"]["offset"], counts, flush=True)
                parent = folder
                folder = root / f"segment-{int(folder.name.split('-')[1]) + 1:04d}"
        except BaseException:
            journal.store(
                root / "status.json",
                {"status": "error", "parent": str(parent), "updated": time.time()},
            )
            raise
        finally:
            if (
                proc is not None
                and proc.poll() is None
                and owned_socket(state / "qmp.sock", proc.pid)
            ):
                with session(state / "qmp.sock", timeout=1800) as sock:
                    request(sock, "quit")
                proc.wait(timeout=60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("iso", "state", "source", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--steps", type=int, default=2000, help="windows per phase")
    parser.add_argument("--first-steps", type=int, default=50)
    parser.add_argument("--delay", type=float, default=0.12)
    parser.add_argument("--target", type=int, default=72000, help="absolute model age in windows")
    parser.add_argument("--budget-gib", type=int, default=96)
    parser.add_argument(
        "--transfer",
        action="store_true",
        help="transfer a recovered model to the clean desktop for the first block only",
    )
    parser.add_argument(
        "--return-guest-marker",
        nargs=6,
        metavar=("SOURCE", "INDEX", "LEFT", "TOP", "RIGHT", "BOTTOM"),
    )
    run(parser.parse_args())
