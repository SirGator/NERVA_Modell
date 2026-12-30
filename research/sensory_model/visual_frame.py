"""Reproduce the first VGA image through the regular VM, varying only the graph and publication."""

import hashlib
import json
import lzma
import subprocess
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from .audit_visual_frame import SCREEN_SHA256, evaluate
from .visual_guest import PROGRAM

FOLDER = Path(__file__).parent / "results"
IMAGE = FOLDER / "visual-frame.ppm.xz"
ARCHIVE = FOLDER / "visual-frame.jsonl.xz"
SEEDS = range(31800, 31824)
MODES = {"auto": "automatic", "carry": "three-accumulated"}
GROUPS = {
    "spatial": [],
    "mixed": ["--hemispheres", "4"],
    "layers": ["--hemispheres", "4", "--layers", "4"],
    "clusters": ["--hemispheres", "4", "--clusters", "4"],
}


def stimulus():
    source = lzma.decompress(IMAGE.read_bytes())
    if hashlib.sha256(source).hexdigest() != SCREEN_SHA256:
        raise ValueError("unexpected guest screen")
    return source


def tasks():
    yield from product([42], ["clusters"], MODES)
    yield from product(SEEDS, GROUPS, MODES)


def launch(binary, image, task, *, compact=False):
    seed, layout, mode = task
    args = [
        binary.resolve(),
        "probe",
        image,
        "--architecture",
        "hippocampal",
        "--fixed-topology",
        "--seed",
        str(seed),
        "--learning-rule",
        MODES[mode],
        "--learning-summary" if compact else "--learning-audit",
        *GROUPS[layout],
    ]
    model = json.loads(subprocess.check_output(args))
    return {"seed": seed, "layout": layout, "mode": mode, "model": model}


def simulate(binary, jobs, *, compact=False):
    with TemporaryDirectory(prefix="nerva-frame-") as root:
        image = Path(root) / "first.ppm"
        image.write_bytes(stimulus())
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            yield from pool.map(lambda task: launch(binary, image, task, compact=compact), tasks())


def read(path):
    stimulus()  # Check the matching image even when replaying the archive without a VM.
    with lzma.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def capture(path, binary, jobs):
    if path.exists():
        for actual, expected in zip(simulate(binary, jobs), read(path), strict=True):
            if actual != expected:
                raise ValueError(
                    f"Different first frame for seed {actual['seed']} {actual['layout']} {actual['mode']}"
                )
        return
    with TemporaryDirectory(prefix="first-frame-", dir=path.parent) as tmp:
        pending = Path(tmp) / path.name
        with lzma.open(pending, "xt", encoding="utf-8", preset=5) as f:
            for row in simulate(binary, jobs):
                f.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")
        evaluate(read(pending))
        path.hardlink_to(pending)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--binary", type=Path, default=PROGRAM)
    parser.add_argument("--jobs", type=int, choices=range(1, 17), default=1)
    parser.add_argument("--simulate", action="store_true", help="Alle Bilder mit nerva-vm prüfen")
    args = parser.parse_args()
    if args.simulate:
        capture(args.archive, args.binary, args.jobs)

    print(json.dumps(evaluate(read(args.archive)), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
