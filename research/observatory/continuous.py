"""Extend an independent desktop exploration through consecutive checkpoints."""

import argparse
import fcntl
import json
import math
from pathlib import Path
import subprocess
import sys

from . import journal


def checkpoint(folder):
    meta = journal.validated(folder)
    if (meta.get("protocol") != "independent-desktop" or meta["mode"] not in ("desktop", "desktop-peak")
            or meta.get("pointer") is None
            or (not meta.get("snapshot") and not meta.get("stop"))
            or not meta.get("native") or meta.get("apps") != ["continue"]):
        raise ValueError(f"{folder} needs a complete independent desktop checkpoint")
    journal.native_input(folder, meta)
    return meta


def continuation(folder, parent, previous, windows):
    current = checkpoint(folder)
    inherited = ("config", "protocol", "mode", "iso", "library", "display_awake",
                 "motor_homeostasis_input_rate", "motor_homeostasis_learning",
                 "motor_homeostasis_metaplasticity", "motor_homeostasis_current_limit", "stop_markers")
    observed_windows = current["observations"]
    if (any(current.get(key) != previous.get(key) for key in inherited)
            or current["parent"] != str(parent)
            or current["parent_hash"] != journal.fingerprint(parent / "meta.json")
            or current["native"]["offset"] != previous["native"]["offset"] + observed_windows
            or (current.get("stop") is None and observed_windows != windows)
            or (current.get("stop") is not None and current["steps"] != windows)):
        raise ValueError(f"{folder} is not the expected continuation")
    return current


def attempt(output, block):
    base = f"block-{block:02d}"
    number = 0
    while True:
        name = f"{base}-retry-{number}" if number else base
        folder = output / name
        manifest = folder / "meta.json"
        used = (folder.exists() or (output / f"{name}-command.json").exists()
                or (output / f"{name}.log").exists())
        if not used:
            return folder, False
        if manifest.is_file() and json.loads(manifest.read_text()).get("completed"):
            return folder, True
        number += 1


def extend(state, source, output, *, blocks, windows, delay, resume=False):
    if blocks <= 0 or windows <= 0 or not math.isfinite(delay) or delay <= 0:
        raise ValueError("use positive block counts, window counts and delay")
    state, parent, output = (path.resolve() for path in (state, source, output))
    previous = checkpoint(parent)
    if previous.get("stop") is not None:
        raise ValueError("a stopped campaign requires a fresh guest environment")
    if not resume:
        output.mkdir(mode=0o700, parents=True)
    manifest = output / "campaign.json"
    plan = dict(state=str(state), source=str(parent), source_hash=journal.fingerprint(parent / "meta.json"),
                blocks=blocks, windows=windows, delay=delay)
    with (output / "campaign.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if resume:
            if not manifest.is_file() or json.loads(manifest.read_text()) != plan:
                raise ValueError("the saved campaign plan differs")
        else:
            journal.store(manifest, plan)
        for block in range(1, blocks + 1):
            child, completed = attempt(output, block)
            if not completed:
                command = [
                    sys.executable, "-B", "-m", "observatory.live", str(state), str(child),
                    "--resume", str(parent), "--mode", previous["mode"], "--steps", str(windows),
                    "--delay", str(delay), "--decision-frames-only", "--checkpoint",
                ]
                journal.store(output / f"{child.name}-command.json", command)
                with (output / f"{child.name}.log").open("x") as log:
                    subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                   check=True, pass_fds=(lock.fileno(),))
            previous = continuation(child, parent, previous, windows)
            parent = child
            print(f"{child} {previous['native']['offset'] * 0.05:.2f} model seconds", flush=True)
            if previous.get("stop") is not None:
                break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--blocks", required=True, type=int)
    parser.add_argument("--windows", required=True, type=int)
    parser.add_argument("--delay", default=0.4, type=float)
    parser.add_argument("--resume", action="store_true", help="complete a stopped campaign's existing plan")
    args = parser.parse_args()
    extend(**vars(args))
