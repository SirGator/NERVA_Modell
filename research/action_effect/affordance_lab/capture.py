"""Measure four physical affordances without a neural policy or image-guided routing."""

import argparse
import json
import traceback
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from random import Random

from baby0.state import fingerprint
from baby0.vm import QEMU, require
from ndm_desktop.vm import ISO
from neural_scaling import runner

from . import lab
from .lab import HERE, LAB, room

KEYS = tuple(lab.QCODE)
ARMS = ("uniform", "reference")
SEED = 94081
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"


def reference_route():
    for step in ("down", "up"):
        for collection in range(3):
            yield from ("ret", "ret", "down", "esc", "down", "ret", "down", "esc", "up", "esc")
            if collection != 2:
                yield step


def prefixes():
    for folder in range(3):
        base = ["down"] * folder
        yield base
        for document in range(2):
            listing = base + ["ret"] + ["down"] * document
            yield listing
            for page in range(2):
                yield listing + ["ret"] + ["down"] * page


def schedule(arm):
    require(arm in ARMS, "unknown measurement")
    rng = Random(SEED)
    route = [rng.choice(KEYS) for _ in range(64)] if arm == "uniform" else list(reference_route())
    require(len(route) == 64, "invalid reference length")
    for step, key in enumerate(route, 1):
        yield "main", step, key
    if arm == "reference":
        for case, (prefix, key) in enumerate(product(prefixes(), KEYS), 1):
            for move in prefix:
                yield "setup", case, move
            yield "test", case, key
            for move in ("esc", "esc", "up", "up"):
                yield "return", case, move


def sensors(frames, records):
    # Pure observation after the guest is closed. No result can drive another key.
    tones, effects = {}, {}
    for row in records:
        before, after = row["before"], row["after"]
        for key in (before, after):
            if key not in tones:
                tones[key] = room.tonic(frames, key, key)
        pair = before, after
        if pair not in effects:
            images = (room.desktop.read_rgb(frames, key) for key in pair)
            effects[pair] = {"pair": list(pair), **room.feedback(*images)}
    return {"tonic": tones, "effects": list(effects.values())}


def collect(root, arm):
    folder = root / arm
    frames = folder / "frames"
    frames.mkdir(mode=0o700, parents=True)
    records, error = [], None
    with (folder / "journal.jsonl").open("x", encoding="utf-8") as file:
        try:
            with lab.guest(folder) as vm:
                before = room.capture.Image.save(frames, room.capture.stable(vm))
                for phase, index, action in schedule(arm):
                    before, row = lab.measure(vm, frames, before, action)
                    record = {"phase": phase, "index": index, **row}
                    records.append(record)
                    print(json.dumps(record, sort_keys=True), file=file, flush=True)
                    if (phase == "main" and index == 64) or (phase == "test" and index % 20 == 0):
                        print(arm, phase, index, flush=True)
        except Exception as exc:
            (folder / "failure.log").write_text(traceback.format_exc())
            error = type(exc).__name__
            print(arm, "failure", error, flush=True)
    return {"arm": arm, "failure": error, "records": records, **sensors(frames, records)}


def sources():
    files = (HERE / "PLAN.md", Path(__file__), HERE / "lab.py", HERE / "guest.py",
             LAB / "baby0/boot.sh", LAB / "baby0/vm.py", LAB / "observatory/rig.py",
             LAB / "context_desktop_loop/study.py", LAB / "action_effect/debian_trajectories/capture.py",
             Path(room.__file__), LAB / "examples/baby1_sensor.rs", LAB / "sensor_adaptation/receptors.rs",
             room.THRESHOLD_LOG, Path(room.detail.__file__).parent / "src/main.rs")
    return {str(p.relative_to(LAB)): fingerprint(p) for p in files}


def metadata():
    return {"sources": sources(), "iso": ISO, "qemu": fingerprint(QEMU),
            "sensor": fingerprint(room.corpus.BINARY), "phasic": fingerprint(room.detail.BINARY),
            "threshold": room.THRESHOLD, "seed": SEED}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    root = args.private.resolve()
    require(not ARCHIVE.exists() and not root.is_relative_to(LAB.parent),
            "preserve old observations and keep raw frames outside repository")
    info = metadata()
    root.mkdir(mode=0o700)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(collect, root, arm) for arm in ARMS]
        records = [job.result() for job in jobs]
    RESULTS.mkdir()
    runner.save(ARCHIVE, {**info, "sessions": records})
    require(info == metadata(), "source or binary drift")


if __name__ == "__main__":
    main()
