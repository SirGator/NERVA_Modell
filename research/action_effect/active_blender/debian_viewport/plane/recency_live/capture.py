"""Paired physical pilot of local motor recency using the established Blender loop."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager, nullcontext
import json
from multiprocessing import get_context
from pathlib import Path
import traceback
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..live_choice import capture as prior


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEED = 95821
ARMS = prior.ARMS
INVENTORY = prior.INVENTORY | {"cells": 13135, "contacts": 1222040}
HOST_REVISION = "872848d4cad1e78fc43fef24c581ce8a3416c8da"
HOST_SHA256 = "0e543e0aa51b33ad4fc73c004cf7218316ca954e7c736af67601761c01ff906c"


def initial(arm):
    require(arm in ARMS[:-1], "not a native arm")
    return {
        "op": "init", "seed": SEED, "learning": arm != "frozen", "relay": True,
        "ports": 4, "early_vote_requires_forecast": True, "outcome": "intact",
        "recency": "cut" if arm == "cut" else "intact",
    }


@contextmanager
def protocol():
    # The published operator, VM harness, frame handling and motor loop are shared.
    # Only the experiment configuration changes, inside one Python process.
    with patch.multiple(prior, SEED=SEED, initial=initial, INVENTORY=INVENTORY):
        yield


def sources():
    files = (HERE / "PLAN.md", Path(__file__), prior.ARCHIVE)
    return prior.sources() | {str(p.relative_to(prior.plane.viewport.LAB)): fingerprint(p) for p in files}


def metadata(assets, binary, revision, digest):
    require(revision == HOST_REVISION and digest == HOST_SHA256
            and fingerprint(binary) == digest, "different native motor engine")
    pilot = runner.load(prior.optics.ARCHIVE)
    guest = prior.plane.metadata(assets)
    require(all(pilot[k] == v for k, v in guest.items()), "pilot media or optical pathway changed")
    return {"guest": guest, "sources": sources(), "host": {"revision": revision, "sha256": digest}}


def exposure(pilot):
    samples = prior.exposure(pilot)
    require(samples == runner.load(prior.ARCHIVE)["samples"], "changed sixteen-step warmup")
    return samples


def collect(root, assets, binary, arm, samples):
    folder = root / arm
    folder.mkdir(mode=0o700)
    session = {"seed": SEED, "arm": arm, "error": None}
    try:
        with protocol(), prior.plane.guest(assets, folder) as vm:
            with (nullcontext() if arm == "uniform" else prior.live.engine.host(binary)) as request:
                session.update(prior.lap(vm, folder, request, arm, samples))
    except Exception as error:
        (folder / "error.log").write_text(traceback.format_exc())
        journal = folder / "journal.jsonl"
        partial = [json.loads(row) for row in journal.read_text().splitlines()] if journal.exists() else []
        session.update(error=type(error).__name__, rows=partial)
    runner.save(folder / "completed.json.gz", session)
    print(arm, session["error"] or "complete", len(session["rows"]), flush=True)
    return session


def capture(root, assets, binary, pilot, revision, digest):
    require(not root.is_relative_to(prior.plane.viewport.LAB.parent) and not root.exists()
            and not ARCHIVE.exists(), "preserve study and keep raw screens private")
    info = metadata(assets, binary, revision, digest)
    samples = exposure(pilot)
    root.mkdir(mode=0o700, parents=True)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(collect, root, assets, binary, arm, samples) for arm in ARMS]
        sessions = [job.result() for job in jobs]
    require(metadata(assets, binary, revision, digest) == info, "inputs changed during capture")
    RESULTS.mkdir(exist_ok=True)
    runner.save(ARCHIVE, info | {"samples": samples, "sessions": sessions})
    require(not any(s["error"] for s in sessions), "incomplete guest journals retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private", "pilot", "assets", "binary"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--host-revision", required=True)
    parser.add_argument("--host-sha256", required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), args.assets.resolve(strict=True), args.binary.resolve(strict=True),
            args.pilot.resolve(strict=True), args.host_revision, args.host_sha256)
