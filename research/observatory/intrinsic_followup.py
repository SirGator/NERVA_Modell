"""Resume the sealed ten-minute replay through 30 and 60 min, offline."""

import argparse
import os
from pathlib import Path

from . import intrinsic_information, intrinsic_line, journal
from .line_history import read


def follow(root, output, binary, last_segment=None):
    root, output, binary = root.resolve(), output.resolve(), binary.resolve()
    first = read(output / "14853/summary.json")
    if (
        output.is_relative_to(root)
        or first["seed"] is not None
        or first["binary"] != journal.fingerprint(binary)
        or first["hashes"]["intact"] != first["expected"]
    ):
        raise ValueError("need a verified ten-minute comparison and its exact original executable")
    final = intrinsic_line.final_path(last_segment, intrinsic_line.HOUR, output)
    for segments in (3, 6):
        archive = final if segments == 6 else None
        intrinsic_line.run(root, output, binary, segments=segments, last_segment=archive)
        offset = intrinsic_line.START + segments * intrinsic_line.STEPS
        # Both later panels use repeated scenes, including archived originals
        # seen during learning. No probes feed back into the stored lineage.
        intrinsic_information.run(root, output, offset=offset, workers=2, last_segment=archive)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=intrinsic_line.BINARY)
    parser.add_argument("--last-segment", type=Path, help="wait for a continuation of segment 6")
    follow(**vars(parser.parse_args()))
