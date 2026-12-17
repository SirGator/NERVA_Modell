"""Verify a fresh Blender render by decoded RGB and receptor output."""

import argparse
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner

from . import sensor


def without_container_hash(bundle):
    # Blender PNG text chunks include date and elapsed render time. The archived
    # original container hashes are retained for custody of the original files.
    return {**bundle, "frames": [{k: v for k, v in frame.items() if k != "png_sha256"}
                                 for frame in bundle["frames"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rendered", type=Path, required=True)
    args = parser.parse_args()
    recorded = runner.load(sensor.ARCHIVE)
    repeated = sensor.measure(args.rendered)
    require(without_container_hash(recorded) == without_container_hash(repeated), "render RGB or receptor signals changed")
    print(len(repeated["frames"]), "identical decoded RGB frames and", len(repeated["rows"]), "exact receptor transitions")


if __name__ == "__main__":
    main()
