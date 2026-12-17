"""Capture the two independent depth-swapped sessions on read-only media."""

import argparse
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..step_transfer import capture as step
from ..step_transfer import export as acquisition_export


HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "results/observations.json.gz"
REFERENCE = "b1440113927f1415bd127d84e9c075fc0fb2d5b7312c2179ee3fb5cb5b0b348f"
FAMILY = "confirmation"
CASES = tuple((FAMILY, scene) for scene in step.base.SCENES)


def reference():
    require(fingerprint(step.ARCHIVE) == REFERENCE, "changed original step archive")
    return runner.load(step.ARCHIVE)


def protocol():
    inputs = (HERE / "PLAN.md", HERE / "prepare.py", Path(__file__),
              Path(step.__file__), step.HERE / "prepare.py", step.prior.HERE / "prepare.py",
              Path(acquisition_export.__file__))
    lab = step.base.viewport.LAB
    viewport = step.base.viewport.boot_script()
    require("-nic none" in viewport and "readonly=on" in viewport, "changed isolation contract")
    return {
        "sources": {str(path.relative_to(lab)): fingerprint(path) for path in inputs},
        "operator": sha256(step.operator().encode()).hexdigest(),
        "launcher": sha256(viewport.encode()).hexdigest(),
        "unit": step.UNIT, "ports": list(step.PORTS), "schedule": step.schedule(), "reference": REFERENCE,
    }


def metadata(assets, scenes):
    original = reference()
    common = {f: fingerprint(assets / f) for f in ("blender.ext4", "userpref.blend")}
    images = {}
    for family, scene in CASES:
        folder = scenes / family / scene
        require(all((folder / f).samefile(assets / f) for f in common), "unpaired media")
        images[f"{family}/{scene}"] = fingerprint(folder / "camera.blend")
    platform = step.base.viewport.display.metadata()
    require(original["assets"] == common and original["platform"] == platform
            and len(set(images.values())) == 2 and set(images.values()).isdisjoint(original["scenes"].values()),
            "changed physical platform or reused scene")
    return protocol() | {"assets": common, "scenes": images, "platform": platform}


def capture(private, assets):
    # The original workers keep their schedule, operator, receipts and isolation.
    with patch.multiple(step, CASES=CASES, metadata=metadata):
        step.capture(private, assets)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), args.assets.resolve(strict=True))
