"""Independent Tesseract run with one text column. No answer or page metadata."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
import subprocess
from .image import normal, check, write


def run(job):
    tessdata, path = job
    p = subprocess.run(
        [
            "tesseract",
            str(path),
            "stdout",
            "--tessdata-dir",
            str(tessdata),
            "-l",
            "deu",
            "--psm",
            "6",
            "--dpi",
            "160",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={**os.environ, "OMP_THREAD_LIMIT": "1", "OMP_NUM_THREADS": "1"},
        timeout=120,
    )
    check(p.returncode == 0, f"tesseract status {p.returncode} for {path.name}")
    return path.stem, normal(p.stdout.decode("utf-8"))


def reference(tessdata, folder, out, workers=4):
    pin = "19d219bbb6672c869d20a9636c6816a81eb9a71796cb93ebe0cb1530e2cdb22d"
    check(
        sha256((tessdata / "deu.traineddata").read_bytes()).hexdigest() == pin,
        "unknown language model",
    )
    inputs = sorted(folder.glob("*.png"))
    check(len(inputs) > 0, "no inputs")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        records = {}
        for i, (name, text) in enumerate(pool.map(run, ((tessdata, p) for p in inputs)), 1):
            records[name] = text
            if i % 50 == 0 or i == len(inputs):
                print(folder.name, i, len(inputs), flush=True)
    write(out, records)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("tessdata", "folder", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--workers", type=int, default=4)
    reference(**vars(p.parse_args()))
