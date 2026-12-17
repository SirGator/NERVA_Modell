"""Actual Blender modal receipts in isolated Debian guests, one continuous graph per native lap."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from itertools import product
import json
from multiprocessing import get_context
from pathlib import Path
from random import Random
from time import monotonic_ns
import traceback

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import capture as viewport
from ...debian_choice import live

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = (95701, 95702)
PILOT = viewport.HERE / "results/viewport.json.gz"
DELTA = {"left": -1, "right": 1, "wait": 0}


def sources():
    files = [HERE / "PLAN.md", Path(__file__), Path(live.__file__), Path(viewport.__file__),
             viewport.HERE / "guest.py", viewport.HERE / "viewport.py", PILOT]
    return live.sources() | {str(p.relative_to(viewport.LAB)): fingerprint(p) for p in files}


def metadata(assets, binary):
    hashes = {name: fingerprint(assets / name) for name in viewport.ASSET_FILES}
    require(all(s["assets"] == hashes for s in runner.load(PILOT)["sessions"]), "changed Blender assets")
    require(fingerprint(binary) == live.BINARY, "changed native host")
    return {"sources": sources(), "assets": hashes, "binary": live.BINARY, "platform": live.display.metadata()}


def fixed_key(seed, n):
    return live.fixed_key(live.SEEDS[SEEDS.index(seed)], n)


def endpoint(position, key):
    require(key in DELTA and -2 <= position <= 2, "unsupported camera action")
    return min(2, max(-2, position + DELTA[key]))


def check_receipt(position, key, target, reports, event):
    require(endpoint(position, key) == target, "impossible change in camera pose")
    expected = None if key == "wait" else {"event": key.upper() + "_ARROW", "pose": target}
    require(event == expected and reports == ([] if key == "wait" else [[key], []]),
            "unconfirmed QMP or modal event")


def execute(vm, frames, before, position, key):
    target = endpoint(position, key)
    require(before.content == vm.read(), "foreground changed during action selection")
    reports = []
    vm.device.log = reports.append
    started, event = monotonic_ns(), None
    if key != "wait":
        vm.device.tap([key], "blender-camera", seconds=0.025)
        event = vm.event()
    keys = [r["values"] for r in reports if r["type"] == "keys"]
    check_receipt(position, key, target, keys, event)
    after = live.IMAGE.save(frames, viewport.stable(vm, before.content, may_change=position != target))
    vm.ready()
    return after, {"event": event, "reports": keys, "display_us": (monotonic_ns() - started) // 1_000,
                   "before_pose": position, "after_pose": target}


def lap(vm, folder, seed, arm, request):
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    before = live.IMAGE.save(frames, viewport.stable(vm))
    position, previous = 0, None
    positions = {"0": before.key}
    init = None if request is None else request(live.initial(seed, arm))
    if init is not None:
        require(init == {"op": "init", "cells": 6543, "contacts": 604430, "ports": 2,
                         "read_us": 43000, "frame_us": 64000}, "changed graph")
    choices = Random(seed ^ 0xD17E)
    rows = []
    with (folder / "journal.jsonl").open("x") as journal:
        for n in range(1, live.WARM + live.FREE + 1):
            started = monotonic_ns()
            before, tonic = live.ROOM.prestate(vm, frames, before)
            proposal = None
            if n <= live.WARM:
                key = fixed_key(seed, n)
            elif request is None:
                key = choices.choice(live.KEYS)
            else:
                proposal = request({"op": "propose", "tonic": tonic})
                key = live.chosen(proposal, previous, n)
            after, hardware = execute(vm, frames, before, position, key)
            # Even a sub-threshold raster change must traverse the original sensor.
            signal = live.ROOM.feedback(before.content, after.content)
            if request is not None:
                payload = live.sensory_request(n, key, tonic, signal["pulse"])
                previous = request(payload)
                live.audit.verify_receipt(payload, previous, n, arm == "frozen")
            position = hardware["after_pose"]
            first = positions.setdefault(str(position), after.key)
            row = {"step": n, "before": before.key, "after": after.key, "key": key,
                   "tonic": tonic, "proposal": proposal, **hardware, **signal, "receipt": previous,
                   "elapsed_us": (monotonic_ns() - started) // 1_000, "repeat_exact": after.key == first}
            print(json.dumps(row, sort_keys=True), file=journal, flush=True)
            rows.append(row)
            before = after
            if n == live.WARM:
                require(position == 0, "missing central pose after exposure")
                print(seed, arm, "exposure complete", flush=True)
    return {"init": init, "rows": rows, "camera_positions": positions}


def collect(root, assets, binary, seed, arm):
    folder = root / f"{seed}-{arm}"
    folder.mkdir(mode=0o700)
    record = {"seed": seed, "arm": arm, "error": None}
    try:
        with viewport.guest(assets, folder) as vm:
            disks = vm.request("query-block")
            require(len(disks) == 2 and all(d["inserted"]["ro"] for d in disks), "unsafe guest media")
            with (nullcontext() if arm == "uniform" else live.engine.host(binary)) as request:
                outcome = lap(vm, folder, seed, arm, request)
        record.update(outcome)
    except Exception as error:
        (folder / "error.log").write_text(traceback.format_exc())
        journal = folder / "journal.jsonl"
        partial = [json.loads(row) for row in journal.read_text().splitlines()] if journal.exists() else []
        record.update(error=type(error).__name__, rows=partial)
    runner.save(folder / "completed.json.gz", record)
    print(seed, arm, record["error"] or "complete", len(record["rows"]), flush=True)
    return record


def capture(root, assets, binary):
    require(not ARCHIVE.exists() and not root.is_relative_to(viewport.LAB.parent),
            "preserve old runs and keep guest screens private")
    info = metadata(assets, binary)
    root.mkdir(mode=0o700, parents=True)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(collect, root, assets, binary, seed, arm)
                for seed, arm in product(SEEDS, live.ARMS)]
        sessions = [job.result() for job in jobs]
    require(metadata(assets, binary) == info, "changed native or optical inputs")
    RESULTS.mkdir(exist_ok=True)
    runner.save(ARCHIVE, info | {"sessions": sessions})
    require(not any(s["error"] for s in sessions), "incomplete guests preserved")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), args.assets.resolve(strict=True), args.binary.resolve(strict=True))
