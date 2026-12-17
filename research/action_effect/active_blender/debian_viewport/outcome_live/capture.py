"""Archived matched pre-exposure, then uninterrupted fresh native decisions in Blender."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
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
from ..native_choice import capture as action
from ...debian_choice import live


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
PILOT = HERE.parent / "outcome_replay/results/pilot.json.gz"
TRANSFER = HERE.parent / "transfer/results/observations.json.gz"
BINARY = "b06e05bb24cfb03e9b57943447db1731813e3984bde8889eea406e3f4a789c3d"
CORPUS = "76c6aba376a0c1b26ead2d9598582fbffd4b88f6d645a9134eb283c8b61b8562"
INVENTORY = {"op": "init", "cells": 6550, "contacts": 604834, "ports": 2,
             "read_us": 43000, "frame_us": 64000}
ARMS = ("intact", "cut", "frozen", "uniform")
FAMILIES = {95721: "pilot", 95722: "mirror"}
CASES = tuple((seed, arm) for seed in FAMILIES for arm in ARMS)
FREE = 32


def sources():
    files = [HERE / "PLAN.md", Path(__file__), Path(action.__file__), Path(viewport.__file__),
             viewport.HERE / "viewport.py", viewport.HERE / "guest.py", TRANSFER, PILOT, action.PILOT]
    require(fingerprint(PILOT) == CORPUS and live.WARM == 16, "different practice")
    return live.sources() | {str(p.relative_to(viewport.LAB)): fingerprint(p) for p in files}


def metadata(assets, binary):
    require(fingerprint(binary) == BINARY and "-nic none" in viewport.boot_script(), "engine or guest mismatch")
    hashes = {scene: {name: fingerprint(folder / name) for name in viewport.ASSET_FILES}
              for scene, folder in assets.items()}
    require(all(s["assets"] == hashes["pilot"] for s in runner.load(action.PILOT)["sessions"]),
            "pilot media changed")
    transfer = runner.load(TRANSFER)
    require(hashes["mirror"] == transfer["assets"] | {"camera.blend": transfer["scenes"]["mirror"]},
            "different mirror scene")
    return {"sources": sources(), "assets": hashes, "binary": BINARY, "platform": viewport.display.metadata()}


def initial(seed, arm):
    require(arm in ARMS[:3], "not a native arm")
    return live.initial(seed, "frozen" if arm == "frozen" else "gated") | {
        "outcome": "intact" if arm == "frozen" else arm}


def exposures(seed):
    pilot = runner.load(PILOT)
    edges = {(r["pose"], r["key"]): r for r in pilot["edges"]}
    require(len(edges) == len(pilot["edges"]) == 10, "ambiguous or missing physical edge")
    keys = live.KEYS if seed % 2 else tuple(reversed(live.KEYS))
    pose, prev = 0, None
    for step in range(1, live.WARM + 1):
        key = keys[(step - 1) % 2]
        edge = edges[pose, key]
        require(edge["tonic"] == pilot["coarse"][edge["before"]] and
                (prev is None or prev == edge["tonic"]), "different receptor context at pilot splice")
        require(edge["pulse"] and edge["target"] == action.endpoint(pose, key) != pose, "blocked practice")
        yield live.sensory_request(step, key, edge["tonic"], edge["pulse"])
        pose, prev = edge["target"], pilot["coarse"][edge["after"]]
    require(pose == 0, "practice did not return to center")


def lap(vm, folder, seed, arm, request):
    readonly = [drive["inserted"]["ro"] for drive in vm.request("query-block")]
    require(readonly == [True, True], "unexpected media")
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    before = live.IMAGE.save(frames, viewport.stable(vm))
    positions, pose = {"0": before.key}, 0
    choices = Random(seed ^ 0xD17E)
    init, prior, practice, rows = None, None, [], []
    if request:
        init = request(initial(seed, arm))
        require(init == INVENTORY, "graph changed")
        for step, payload in enumerate(exposures(seed), 1):
            prior = request(payload)
            live.audit.verify_receipt(payload, prior, step, arm == "frozen")
            practice.append(prior)
        runner.save(folder / "exposure.json.gz", practice)
    with (folder / "journal.jsonl").open("x") as journal:
        for i in range(1, FREE + 1):
            step = live.WARM + i
            started = monotonic_ns()
            before, tonic = live.ROOM.prestate(vm, frames, before)
            proposal = request({"op": "propose", "tonic": tonic}) if request else None
            key = live.chosen(proposal, prior, step) if request else choices.choice(live.KEYS)
            after, hardware = action.execute(vm, frames, before, pose, key)
            signal = live.ROOM.feedback(before.content, after.content)
            if request:
                payload = live.sensory_request(step, key, tonic, signal["pulse"])
                prior = request(payload)
                live.audit.verify_receipt(payload, prior, step, arm == "frozen")
            pose = hardware["after_pose"]
            first = positions.setdefault(str(pose), after.key)
            row = {"step": step, "before": before.key, "after": after.key, "key": key,
                   "tonic": tonic, "proposal": proposal, **hardware, **signal, "receipt": prior,
                   "elapsed_us": (monotonic_ns() - started) // 1_000, "repeat_exact": after.key == first}
            print(json.dumps(row, sort_keys=True), file=journal, flush=True)
            rows.append(row)
            before = after
    return {"rows": rows, "camera_positions": positions, "readonly": readonly, "init": init, "practice": practice}


def collect(root, assets, binary, seed, arm):
    folder = root / f"{seed}-{arm}"
    folder.mkdir(mode=0o700)
    session = {"seed": seed, "scene": FAMILIES[seed], "arm": arm, "error": None}
    try:
        with viewport.guest(assets, folder) as vm:
            with (nullcontext() if arm == "uniform" else live.engine.host(binary)) as request:
                session.update(lap(vm, folder, seed, arm, request))
    except Exception as error:
        (folder / "error.log").write_text(traceback.format_exc())
        journal = folder / "journal.jsonl"
        partial = [json.loads(row) for row in journal.read_text().splitlines()] if journal.exists() else []
        session.update(error=type(error).__name__, rows=partial)
    runner.save(folder / "completed.json.gz", session)
    print(seed, arm, session["error"] or "complete", len(session["rows"]), flush=True)
    return session


def capture(root, assets, binary):
    require(not root.is_relative_to(viewport.LAB.parent) and not root.exists() and not ARCHIVE.exists(),
            "private screen directory and study must be fresh")
    info = metadata(assets, binary)
    root.mkdir(mode=0o700, parents=True)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(collect, root, assets[FAMILIES[seed]], binary, seed, arm) for seed, arm in CASES]
        sessions = [job.result() for job in jobs]
    require(metadata(assets, binary) == info, "inputs changed")
    RESULTS.mkdir(exist_ok=True)
    runner.save(ARCHIVE, info | {"sessions": sessions})
    require(not any(s["error"] for s in sessions), "incomplete journals retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private", "pilot", "mirror", "binary"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), {"pilot": args.pilot, "mirror": args.mirror}, args.binary.resolve(strict=True))
