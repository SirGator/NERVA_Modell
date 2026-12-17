"""Fresh continuous crossings with the unmodified Debian viewport translation operator."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import capture as base


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
TRAINING = "40672093705c8710e67bdd951e72a2e47b4691f51fec832cb5b2bde721fd9649"
CASES = tuple((scene, "translation") for scene in base.SCENES)
ACTIONS = ("wait", "left", "left",
           "wait", "left", "right", "right", "right", "right",
           "wait", "right", "left", "left", "left", "left",
           "wait", "right", "right", "wait")


def reference():
    require(fingerprint(base.ARCHIVE) == TRAINING, "changed acquisition archive")
    original = runner.load(base.ARCHIVE)
    require(all(original[k] == v for k, v in base.sources().items()), "prior laboratory changed")
    return original


def sources():
    files = (HERE / "PLAN.md", HERE / "prepare.py", Path(__file__))
    return {str(p.relative_to(base.viewport.LAB)): fingerprint(p) for p in files}


def metadata(assets, scenes):
    ref = reference()
    info = base.metadata(assets, scenes)
    require(all(info[k] == ref[k] for k in ("platform", "assets", "operators", "step")) and
            set(info["scenes"].values()).isdisjoint(ref["scenes"].values()), "invalid visual transfer")
    return {"sources": sources(), "training": TRAINING, "schedule": list(ACTIONS),
            "operator": info["operators"]["translation"],
            **{k: info[k] for k in ("platform", "assets", "scenes", "step")}}


def collect(root, scene, condition):
    # The order changes in this dedicated child only. The original guest,
    # modal driver, image capture and individual receipt checks are retained.
    with patch.object(base.physical, "schedule", lambda first: ACTIONS):
        return base.collect(root, scene, condition)


def capture(root, assets):
    require(not root.is_relative_to(base.viewport.LAB.parent) and not (root / "sources.json").exists(),
            "private empty folder required")
    scenes = root / "scenes"
    for scene, filename in product(base.SCENES, ("blender.ext4", "userpref.blend")):
        (scenes / scene / filename).symlink_to(assets / filename)
    info = metadata(assets, scenes)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        sessions = [workers.submit(collect, root, *case) for case in CASES]
        sessions = [job.result() for job in sessions]
    require(metadata(assets, scenes) == info, "changed guest inputs")
    require(not any(s["error"] for s in sessions), "incomplete guest journals retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), args.assets.resolve(strict=True))
