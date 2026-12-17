"""Run the original whole-frame sensors on the new private RGB captures."""

import argparse
from pathlib import Path
from unittest.mock import patch

from baby0.vm import require
from neural_scaling import runner

from . import capture
from ..step_transfer import export as original


def encode(private, assets, fine):
    with patch.multiple(capture.step, CASES=capture.CASES, metadata=capture.metadata):
        return original.encode(private, assets, fine)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--private", required=True, type=Path)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--sensor", required=True, type=Path)
    parser.add_argument("--archive", default=capture.ARCHIVE, type=Path)
    args = parser.parse_args()
    require(args.command == "verify" or not args.archive.exists(), "preserve prior observations")
    measured = encode(args.private.resolve(), args.assets.resolve(), args.sensor.resolve())
    if args.command == "record":
        args.archive.parent.mkdir(exist_ok=True)
        runner.save(args.archive, measured)
    require(runner.load(args.archive) == measured, "different full sensor replay")
    print("verified", len(measured["sessions"]), "guests", len(measured["stimuli"]), "images",
          len(measured["phasic"]), "pairs", len(measured["triples"]), "triples")
