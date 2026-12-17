"""Measure the unchanged Euler circuits with the independently pinned mirror scene."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..transition_bank import capture as bank

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
HORIZONTAL = HERE.parents[1] / "transfer/results/observations.json.gz"
REFERENCE_HASH = "f22f33338cd356a5d12e5c04a11ed5d25316b4261c65dbfb1e9f51509a141ddc"
HORIZONTAL_HASH = "1b49c569d60396a25581cb9f76ec7be7c5befe28e3bc9626b9146c5218fd85ce"
MIRROR = "0262072e1735987dff1c40dbb1718da3cc441edfa952814e807f0c178f9f9132"


def specification():
    require(fingerprint(bank.ARCHIVE) == REFERENCE_HASH and fingerprint(HORIZONTAL) == HORIZONTAL_HASH,
            "changed physical reference")
    base, prior = runner.load(bank.ARCHIVE), runner.load(HORIZONTAL)
    guest = base["guest"]
    require(fingerprint(Path(bank.__file__)) == base["capture"] and
            guest["sources"] == bank.plane.sources() and prior["scenes"]["mirror"] == MIRROR and
            guest["assets"]["camera.blend"] != MIRROR and
            guest["assets"] == prior["assets"] | {"camera.blend": guest["assets"]["camera.blend"]},
            "different experiment implementation or media")
    require(base["orders"] == {order: bank.route(order) for order in bank.ORDERS},
            "route differs from published study")
    guest["assets"]["camera.blend"] = MIRROR
    return {"guest": guest, "orders": base["orders"], "plan": fingerprint(HERE / "PLAN.md"),
            "capture": fingerprint(Path(__file__)), "reference": REFERENCE_HASH,
            "scene": "mirror", "horizontal": HORIZONTAL_HASH}


def metadata(assets):
    manifest = specification()
    require(manifest["guest"] == bank.plane.metadata(assets), "unregistered guest or scene")
    return manifest


def capture(root, assets):
    require(not root.is_relative_to(bank.plane.viewport.LAB.parent) and not root.exists(),
            "private screen directory must be fresh")
    info = metadata(assets)
    root.mkdir(mode=0o700, parents=True)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        pairs = [workers.submit(bank.collect, root, assets, order) for order in bank.ORDERS]
        sessions = [job.result() for job in pairs]
    require(metadata(assets) == info, "physical inputs changed")
    runner.save(root / "capture.json.gz", info | {"sessions": sessions})
    require(not any(s["error"] for s in sessions), "incomplete journals retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), args.assets.resolve(strict=True))
