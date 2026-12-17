"""Capture two fresh Debian Blender trajectories with the native release gate."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from multiprocessing import get_context
from pathlib import Path
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..recency_live import capture as repeat


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
ARMS = ("intact", "cut")
HOST_REVISION = "945446bc9558a982d20a56359cc7f2d63ece0430"
HOST_SHA256 = "b8f412c04bc4eb5814e639cd49918ad8ef93a27ced8b8ac3612dec41a8831612"
INVENTORY = repeat.INVENTORY | {"cells": 13107, "contacts": 1221984}


def initial(arm):
    require(arm in ARMS, "unknown release arm")
    return repeat.initial(arm) | {"recency_release": True}


@contextmanager
def protocol():
    with patch.multiple(repeat.prior, SEED=repeat.SEED, initial=initial, INVENTORY=INVENTORY):
        yield


def sources():
    paths = (HERE / "PLAN.md", Path(__file__), repeat.ARCHIVE)
    return repeat.sources() | {str(p.relative_to(repeat.prior.plane.viewport.LAB)): fingerprint(p) for p in paths}


def metadata(assets, binary, revision):
    require(revision == HOST_REVISION and fingerprint(binary) == HOST_SHA256, "different release executable")
    old = runner.load(repeat.ARCHIVE)
    guest = repeat.prior.plane.metadata(assets)
    require(guest == old["guest"], "different Debian or Blender media")
    return {"guest": guest, "sources": sources(), "host": {"revision": revision, "sha256": HOST_SHA256}}


def collect(root, assets, binary, arm, samples):
    with patch.object(repeat, "protocol", protocol):
        return repeat.collect(root, assets, binary, arm, samples)


def capture(root, assets, binary, pilot, revision):
    require(not root.is_relative_to(repeat.prior.plane.viewport.LAB.parent) and not root.exists()
            and not ARCHIVE.exists(), "preserve previous captures and keep pixels private")
    info = metadata(assets, binary, revision)
    samples = repeat.exposure(pilot)
    require(samples == runner.load(repeat.ARCHIVE)["samples"], "different original exposure")
    root.mkdir(mode=0o700, parents=True)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(collect, root, assets, binary, arm, samples) for arm in ARMS]
        sessions = [job.result() for job in jobs]
    require(metadata(assets, binary, revision) == info, "inputs changed during capture")
    RESULTS.mkdir(exist_ok=True)
    runner.save(ARCHIVE, info | {"samples": samples, "sessions": sessions})
    require(not any(s["error"] for s in sessions), "incomplete guest journals retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private", "pilot", "assets", "binary"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--host-revision", required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), args.assets.resolve(strict=True), args.binary.resolve(strict=True),
            args.pilot.resolve(strict=True), args.host_revision)
