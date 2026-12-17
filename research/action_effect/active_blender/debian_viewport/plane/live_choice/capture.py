"""One paired four-port start, eight archived routes, then live two-axis Blender actions."""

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

from .. import capture as plane, verify as optics
from ...outcome_live import capture as linear

live = linear.live
ARMS = linear.ARMS
SEED = 95741
KEYS = ("left", "right", "down", "up")
HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
INVENTORY = linear.INVENTORY | {"cells": 11178, "contacts": 1208516, "ports": 4}


def sources():
    files = (Path(__file__), HERE / "PLAN.md", Path(linear.__file__), Path(optics.__file__), optics.ARCHIVE)
    return live.sources() | {str(p.relative_to(plane.viewport.LAB)): fingerprint(p) for p in files}


def metadata(assets, binary):
    require(fingerprint(binary) == linear.BINARY, "different native motor engine")
    pilot = runner.load(optics.ARCHIVE)
    info = plane.metadata(assets)
    require(all(pilot[k] == v for k, v in info.items()), "pilot media or optical pathway changed")
    return {"guest": info, "sources": sources(), "binary": linear.BINARY}


def exposure(pilot):
    data = runner.load(optics.ARCHIVE)
    optics.summarize(data)
    sequence = data["rows"][1:9]
    require(runner.load(pilot / "capture.json.gz")["rows"] == data["rows"], "physical source mismatch")
    observed = live.display.prior.sensors(pilot / "frames", sequence)
    effects = {tuple(r["pair"]): r for r in observed["effects"]}
    prior = {tuple(r["pair"]): r for r in data["phasic"]}
    samples = []
    for row in sequence:
        pair = row["before"], row["after"]
        require(effects[pair] == prior[pair], "different signed exposure")
        samples.append({"op": "experience", "motor": KEYS.index(row["key"]),
                        "tonic": observed["tonic"][row["before"]], "pulses": effects[pair]["pulse"]})
    require(observed["tonic"][sequence[-1]["after"]] == samples[0]["tonic"], "center reset in practice")
    return samples


def initial(arm):
    return linear.initial(SEED, arm) | {"ports": 4}


def chosen(proposal, prior, n):
    require(proposal["opportunity"] == n and proposal["op"] == "propose" and proposal["changes"] == 0,
            "changed decision")
    trace = [] if prior["motor"] == "wait" else [[1, prior["motor"]]]
    require(proposal["trace_copy"] == trace and
            {a for _, a in proposal["trace_latches"]} == {a for _, a in prior["sensory"]} and
            proposal["outcome"]["weights"] == prior["outcome_weights"], "detached motor trace")
    require(all(0 < t <= 43000 for t in proposal["quorum_us"] if t is not None), "outside read window")
    port = live.audit.action(proposal)
    return "wait" if port == "wait" else KEYS[port]


def feedback(key, signal):
    return {"op": "feedback", "motor": "wait" if key == "wait" else KEYS.index(key), "pulses": signal}


def lap(vm, folder, request, arm, samples):
    ro = [device["inserted"]["ro"] for device in vm.request("query-block")]
    require(ro == [True, True], "unexpected media")
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    before = plane.IMAGE.save(frames, plane.viewport.stable(vm))
    generation = Random(SEED ^ 0xD17E)
    init, prior, practice, rows, position = None, None, [], [], [0, 0]
    if request:
        init = request(initial(arm))
        require(init == INVENTORY, "graph changed")
        for step, payload in enumerate(samples * 2, 1):
            prior = request(payload)
            live.audit.verify_receipt(payload, prior, step, arm == "frozen")
            practice.append(prior)
        runner.save(folder / "exposure.json.gz", practice)
    with (folder / "journal.jsonl").open("x") as journal:
        for step in range(17, 49):
            started = monotonic_ns()
            before, tonic = live.ROOM.prestate(vm, frames, before)
            proposal = request({"op": "propose", "tonic": tonic}) if request else None
            key = chosen(proposal, prior, step) if request else generation.choice(KEYS)
            target = plane.endpoint(position, key)
            require(vm.read() == before.content, "changed foreground")
            reports, event, onset = [], None, monotonic_ns()
            vm.device.log = reports.append
            if key != "wait":
                vm.device.tap([key], "blender-camera-plane", seconds=0.025)
                event = vm.event()
            keys = [r["values"] for r in reports if r["type"] == "keys"]
            plane.receipt(position, key, target, keys, event)
            after = plane.IMAGE.save(frames, plane.viewport.stable(vm, before.content, may_change=position != target))
            vm.ready()
            display = (monotonic_ns() - onset) // 1_000
            signal = live.ROOM.feedback(before.content, after.content)
            if request:
                payload = feedback(key, signal["pulse"])
                prior = request(payload)
                live.audit.verify_receipt(payload, prior, step, arm == "frozen")
            row = {"step": step, "key": key, "before_pose": position, "after_pose": target, "tonic": tonic,
                   "before": before.key, "after": after.key, "event": event, "reports": keys,
                   "proposal": proposal, "receipt": prior, "display_us": display,
                   "elapsed_us": (monotonic_ns() - started) // 1_000, **signal}
            print(json.dumps(row, sort_keys=True), file=journal, flush=True)
            rows.append(row)
            before, position = after, target
    return {"rows": rows, "readonly": ro, "init": init, "practice": practice}


def collect(root, assets, binary, arm, samples):
    folder = root / arm
    folder.mkdir(mode=0o700)
    session = {"seed": SEED, "arm": arm, "error": None}
    try:
        with plane.guest(assets, folder) as vm:
            with (nullcontext() if arm == "uniform" else live.engine.host(binary)) as request:
                session.update(lap(vm, folder, request, arm, samples))
    except Exception as error:
        (folder / "error.log").write_text(traceback.format_exc())
        journal = folder / "journal.jsonl"
        partial = [json.loads(row) for row in journal.read_text().splitlines()] if journal.exists() else []
        session.update(error=type(error).__name__, rows=partial)
    runner.save(folder / "completed.json.gz", session)
    print(arm, session["error"] or "complete", len(session["rows"]), flush=True)
    return session


def capture(root, assets, binary, pilot):
    require(not root.is_relative_to(plane.viewport.LAB.parent) and not root.exists() and not ARCHIVE.exists(),
            "private screen directory and study must be fresh")
    info = metadata(assets, binary)
    samples = exposure(pilot)
    root.mkdir(mode=0o700, parents=True)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        sessions = [workers.submit(collect, root, assets, binary, arm, samples) for arm in ARMS]
        sessions = [job.result() for job in sessions]
    require(metadata(assets, binary) == info, "inputs changed")
    RESULTS.mkdir(exist_ok=True)
    runner.save(ARCHIVE, info | {"samples": samples, "sessions": sessions})
    require(not any(s["error"] for s in sessions), "incomplete journals retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private", "pilot", "assets", "binary"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), args.assets, args.binary.resolve(strict=True), args.pilot)
