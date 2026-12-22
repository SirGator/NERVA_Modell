"""Extend an independent desktop exploration through consecutive checkpoints."""

import argparse
import math
from pathlib import Path
import subprocess
import sys

from . import journal


def checkpoint(folder):
    meta = journal.validated(folder)
    if (meta.get("protocol") != "independent-desktop" or meta["mode"] not in ("desktop", "desktop-peak")
            or meta.get("pointer") is None
            or not meta.get("snapshot") or not meta.get("native") or meta.get("apps") != ["continue"]):
        raise ValueError(f"{folder} needs a complete independent desktop checkpoint")
    journal.native_input(folder, meta)
    return meta


def extend(state, source, output, *, blocks, windows, delay):
    if blocks <= 0 or windows <= 0 or not math.isfinite(delay) or delay <= 0:
        raise ValueError("use positive block counts, window counts and delay")
    state, parent, output = (path.resolve() for path in (state, source, output))
    previous = checkpoint(parent)
    output.mkdir(mode=0o700, parents=True)
    for block in range(1, blocks + 1):
        child = output / f"block-{block:02d}"
        parent_hash = journal.fingerprint(parent / "meta.json")
        command = [
            sys.executable, "-B", "-m", "observatory.live", str(state), str(child),
            "--resume", str(parent), "--mode", previous["mode"], "--steps", str(windows),
            "--delay", str(delay), "--decision-frames-only", "--checkpoint",
        ]
        journal.store(output / f"{child.name}-command.json", command)
        with (output / f"{child.name}.log").open("x") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        current = checkpoint(child)
        if (current["parent"] != str(parent) or current["parent_hash"] != parent_hash
                or current["native"]["offset"] != previous["native"]["offset"] + windows
                or current["observations"] != windows):
            raise ValueError(f"{child} is not the expected continuation")
        print(f"{child} {current['native']['offset'] * 0.05:.2f} model seconds", flush=True)
        parent, previous = child, current


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--blocks", required=True, type=int)
    parser.add_argument("--windows", required=True, type=int)
    parser.add_argument("--delay", default=0.4, type=float)
    args = parser.parse_args()
    extend(args.state, args.source, args.output, blocks=args.blocks, windows=args.windows, delay=args.delay)
