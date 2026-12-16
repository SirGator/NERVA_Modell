"""Exploratory open-loop check on actual terminal images. No access to live guests."""

import argparse
import gzip
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_choice.analysis import check
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from .study import BIN, HERE

ROOT = HERE / "results"
SEED = 87601
FAMILY = 8761
CYCLES = 6


def collect(private, bundle):
    check(
        checksum(BIN) == runner.load(ROOT / "manifest.json.gz")["binary"],
        "different host",
    )
    with TemporaryDirectory() as tmp:
        paths = {}
        for name in sorted(bundle):
            folder = private / "replication" / name
            slot = runner.load(folder / "current.json")["slot"]
            raw = gzip.decompress((folder / slot / "screen.rgb.gz").read_bytes())
            check(
                sha256(raw).hexdigest()
                == json.loads(bundle[name]["lines"][-1])["after"],
                "final frame differs",
            )
            path = Path(tmp) / name
            path.write_bytes(raw)
            paths[name] = path
        data = {
            "seed": SEED,
            "sensor": FAMILY,
            "sources": [bundle[name]["digest"] for name in paths],
        }
        for arm in ("joint", "blind"):
            replies = []
            with subprocess.Popen(
                [BIN, "--stream", str(SEED), str(FAMILY), arm],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                cwd=tmp,
            ) as proc:
                try:
                    for _ in range(CYCLES):
                        for path in paths.values():
                            replies.append(
                                exchange(
                                    proc,
                                    {"width": 1280, "height": 800, "path": str(path)},
                                )
                            )
                    proc.stdin.close()
                    check(proc.wait(timeout=10) == 0, "host")
                finally:
                    if proc.poll() is None:
                        proc.kill()
            data[arm] = replies
    return data


def verify(data, bundle):
    check((data["seed"], data["sensor"]) == (SEED, FAMILY), "assignment")
    check(
        data["sources"] == [bundle[name]["digest"] for name in sorted(bundle)],
        "source order",
    )
    check(len(data["joint"]) == CYCLES * 12, "history length")
    for step, (a, b) in enumerate(
        zip(data["joint"], data["blind"], strict=True), start=1
    ):
        check(
            (a["mode"], b["mode"]) == ("joint", "blind")
            and a["step"] == b["step"] == step,
            "stream identity",
        )
    different = sum(
        {**a, "mode": "blind"} != b
        for a, b in zip(data["joint"], data["blind"], strict=True)
    )
    check(
        different == 0 and data["joint"][-1]["fields"] == [1] * 7,
        "fixed replay changed",
    )
    print(
        "Fixed replay",
        len(data["joint"]),
        "paired steps,",
        different,
        "different responses, final fields",
        data["joint"][-1]["fields"],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private", type=Path)
    p.add_argument("--generate", action="store_true")
    args = p.parse_args()
    bundle = runner.load(ROOT / "desktop.json.gz")
    file = ROOT / "replay.json.gz"
    if args.private:
        observed = collect(args.private, bundle)
        if args.generate:
            check(not file.exists(), "already generated")
            runner.save(file, observed)
        check(runner.load(file) == observed, "private replay")
    verify(runner.load(file), bundle)
