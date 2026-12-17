"""Fresh RGB → native choice → Debian keyboard → fresh RGB → native motor copy."""

import argparse
import json
import traceback
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from random import Random
from time import monotonic_ns

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ...affordance_opponent_probe import analysis as audit, study as engine
from ..debian import capture as display

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
BINARY = "3ab6834b476ebc2bda2c37c84f0cbddf54a94605d782f8c327569d1c4cf5946d"
DISPLAY = "b670d5eb502ac39c44fbbb5c5a14988cab8ceb76a639c40d3d1a8eabb930636d"
KEYS = ("left", "right")
ARMS = ("gated", "frozen", "uniform")
SEEDS = (95601, 95602)
WARM = 16
FREE = 16
ROOM = display.lab.room
IMAGE = ROOM.capture.Image


def sources():
    files = (Path(__file__), HERE / "PLAN.md", display.ARCHIVE,
             Path(audit.__file__), Path(engine.__file__), display.LAB / "ndm_desktop/model.py")
    require(fingerprint(display.ARCHIVE) == DISPLAY, "changed display reference")
    return display.sources() | {str(p.relative_to(display.LAB)): fingerprint(p) for p in files}


def initial(seed, arm):
    return {"op": "init", "seed": seed, "ports": 2, "learning": arm == "gated",
            "early_vote_requires_forecast": True, "relay": True}


def fixed_key(seed, n):
    require(n in range(1, WARM + 1), "no imposed keys in the free phase")
    return KEYS[(n + SEEDS.index(seed)) % 2]


def as_motor(key):
    return "wait" if key == "wait" else KEYS.index(key)


def chosen(proposal, previous, n):
    """Check provenance and native quorum before any actuator call."""
    require(proposal["op"] == "propose" and proposal["opportunity"] == n and
            proposal["changes"] == 0, "invalid native step")
    require(proposal["trace_copy"] == ([] if previous["motor"] == "wait" else [[1, previous["motor"]]]),
            "lost predecessor copy")
    trace = {a for _, a in previous["sensory"]}
    require({a for _, a in proposal["trace_latches"]} == trace, "lost previous signed receipt")
    for field in ("quorum_us", "prepared_us", "ready_us", "opponent_us", "forecast", "matches"):
        require(len(proposal[field]) == 2, "unexpected port count")
    for forecast, matches in zip(proposal["forecast"], proposal["matches"], strict=True):
        require({a for _, a in matches} <= {a for _, a in forecast} & {a ^ 1 for a in trace},
                "match without opposite sign")
    votes = sorted((t, i) for i, t in enumerate(proposal["quorum_us"]) if t is not None)
    require(all(0 < t <= 43_000 for t, _ in votes), "invalid motor timing")
    winner = "wait" if not votes or (len(votes) == 2 and votes[1][0] - votes[0][0] < 50) else votes[0][1]
    port = proposal["action"]
    require(port == winner and type(port) is type(winner), "action outside confirmed native quorum")
    return "wait" if port == "wait" else KEYS[port]


def sensory_request(n, key, tonic, pulse):
    motor = as_motor(key)
    if n <= WARM:
        return {"op": "experience", "motor": motor, "tonic": tonic, "pulses": pulse}
    return {"op": "feedback", "motor": motor, "pulses": pulse}


def check_surface(before, key, reports, event, after, ordered):
    require(key in (*KEYS, "wait"), "unknown camera actuator")
    expected = None if key == "wait" else {"hardware": display.KEYS[key], "key": key}
    require(expected == event and reports == ([] if key == "wait" else [[key], []]),
            "missing or unpaired hardware report")
    step = {"left": -1, "right": 1, "wait": 0}[key]
    target = max(0, min(4, ordered.index(before) + step))
    require(after == ordered[target], "unexpected displayed image")


def execute(vm, frames, before, key, ordered):
    """A missing receipt or any non-display surface ends the session before feedback."""
    require(key in (*KEYS, "wait"), "unapproved actuator")
    require(vm.read() == before.content, "pre-action display changed")
    reports = []
    vm.device.log = reports.append
    started, event = monotonic_ns(), None
    if key != "wait":
        vm.device.tap([key], "camera", seconds=0.025)
        event = vm.event()
        require(event == {"hardware": display.KEYS[key], "key": key}, "keyboard receipt mismatch")
    picture = display.lab.desktop.next_picture(vm, started / 1e9)
    require(picture == ROOM.capture.stable(vm), "unstable camera output")
    vm.ready()  # A queued second or unsolicited keyboard event fails this check.
    after = IMAGE.save(frames, picture)
    keys = [r["values"] for r in reports if r["type"] == "keys"]
    check_surface(before.key, key, keys, event, after.key, ordered)
    return after, {"event": event, "reports": keys, "display_us": (monotonic_ns() - started) // 1_000}


def lap(vm, folder, ordered, seed, arm, request):
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    before = IMAGE.save(frames, ROOM.capture.stable(vm))
    require(before.key == ordered[2], "guest not at center")
    init = None if request is None else request(initial(seed, arm))
    if init is not None:
        require(init == {"op": "init", "cells": 6543, "contacts": 604430, "ports": 2,
                         "read_us": 43000, "frame_us": 64000}, "native graph changed")
    choices = Random(seed ^ 0xD17E)
    rows, previous = [], None
    with (folder / "journal.jsonl").open("x") as journal:
        for n in range(1, WARM + FREE + 1):
            started = monotonic_ns()
            before, tonic = ROOM.prestate(vm, frames, before)
            proposal = None
            if n <= WARM:
                key = fixed_key(seed, n)
            elif request is None:
                key = choices.choice(KEYS)
            else:
                proposal = request({"op": "propose", "tonic": tonic})
                key = chosen(proposal, previous, n)
            after, hardware = execute(vm, frames, before, key, ordered)
            signal = ROOM.feedback(before.content, after.content)
            require(bool(signal["pulse"]) == bool(signal["pixels"]) == (before.key != after.key),
                    "unresolved display change")
            if request is not None:
                payload = sensory_request(n, key, tonic, signal["pulse"])
                previous = request(payload)
                audit.verify_receipt(payload, previous, n, arm == "frozen")
            row = {"step": n, "before": before.key, "after": after.key, "key": key,
                   "tonic": tonic, "proposal": proposal, **hardware, **signal, "receipt": previous,
                   "elapsed_us": (monotonic_ns() - started) // 1_000}
            print(json.dumps(row, sort_keys=True), file=journal, flush=True)
            rows.append(row)
            before = after
            if n == WARM:
                require(before.key == ordered[2], "incorrect start after matched exposure")
                print(seed, arm, "exposure complete", flush=True)
    return init, rows


def collect(root, rendered, inputs, binary, seed, arm):
    folder = root / f"{seed}-{arm}"
    folder.mkdir(mode=0o700)
    record = {"seed": seed, "arm": arm, "error": None}
    try:
        ordered = [r["rgb"] for r in inputs]
        with display.viewer(rendered, inputs, folder) as vm:
            with (nullcontext() if arm == "uniform" else engine.host(binary)) as request:
                init, rows = lap(vm, folder, ordered, seed, arm, request)
        record.update(init=init, rows=rows)
    except Exception as error:
        (folder / "error.log").write_text(traceback.format_exc())
        record.update(error=type(error).__name__)
    runner.save(folder / "completed.json.gz", record)
    print(seed, arm, record["error"] or "complete", flush=True)
    return record


def capture(root, rendered, binary):
    require(not ARCHIVE.exists() and not root.is_relative_to(display.LAB.parent),
            "preserve previous runs and keep raw images private")
    original = runner.load(display.ARCHIVE)
    meta = display.metadata()
    require(meta == {k: original[k] for k in meta} and fingerprint(binary) == BINARY,
            "guest, receptor or motor binary changed")
    inputs = display.render_inputs(rendered)
    require(inputs == original["inputs"], "rendered display changed")
    evidence = {"binary": BINARY, "sources": sources(), "display": DISPLAY}
    root.mkdir(mode=0o700, parents=True)
    runner.save(root / "sources.json", evidence)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(collect, root, rendered, inputs, binary, seed, arm)
                for seed, arm in product(SEEDS, ARMS)]
        sessions = [job.result() for job in jobs]
    require(display.metadata() == meta and display.render_inputs(rendered) == inputs and
            sources() == evidence["sources"] and fingerprint(binary) == BINARY, "sources changed")
    RESULTS.mkdir(exist_ok=True)
    runner.save(ARCHIVE, evidence | {"sessions": sessions})
    require(not any(r["error"] for r in sessions), "incomplete laps preserved")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--rendered", type=Path, required=True)
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), args.rendered.resolve(strict=True), args.binary.resolve(strict=True))
