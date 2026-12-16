"""Generate paired images, run the native host, and archive unscored measurements."""

import argparse
import itertools
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from ndm0 import host
from ndm_choice.analysis import check
from neural_scaling import runner
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BIN = LAB / "target/release/examples/relay_transfer"
BANK = 384
SEEDS = tuple(range(89001, 89007))
FAMILIES = tuple(range(8911, 8917))
CAPTURES = (88081, 88082, 88083, 88084)
LIMIT = 150


def synthetic(root, family):
    draw = random.Random(family)
    tiles = draw.sample(range(64), k=28)
    common = tiles[:12]
    dims = (64, 64)
    paths = []
    for role, scene in itertools.product(("reference", "probe"), range(4)):
        x = np.full((8, 8, 3), 88, dtype=np.uint8)
        feature = tiles[12 + 4 * scene : 16 + 4 * scene]
        for tile in common + feature:
            channel = (tile + family) % 3
            x[tile // 8, tile % 8, channel] = 161
        if role == "probe":
            for tile in draw.sample([t for t in range(64) if t not in tiles], k=2):
                x[tile // 8, tile % 8, (tile + scene) % 3] = 104
        image = np.repeat(np.repeat(x, 8, axis=0), 8, axis=1)
        file = root / f"{family}-{role}-{scene}.rgb"
        file.write_bytes(image.tobytes())
        paths.append(file)
    return dims, paths


def desktop(private):
    previous = runner.load(LAB / "sensor_adaptation/results/observations.json.gz")
    check(
        [item["seed"] for item in previous["captures"]] == list(CAPTURES),
        "capture inputs",
    )
    all_captures = []
    for info in previous["captures"]:
        seed = info["seed"]
        folder = private / str(seed)
        files = []
        check(len(info["scenes"]) == 6, "incomplete capture")
        for role, scene in itertools.product(("reference", "probe"), info["scenes"]):
            file = folder / f"{scene['state']}-{role}.rgb"
            check(
                checksum(file) == scene["images"][role]["sha256"],
                "changed Debian input",
            )
            files.append(file)
        all_captures.append((seed, info["dimensions"], files))
    return all_captures


def task_rows(temporary, private):
    datasets = [("raster", f, *synthetic(temporary, f)) for f in FAMILIES]
    datasets += [
        ("desktop", seed, dims, files) for seed, dims, files in desktop(private)
    ]
    for kind, family, (w, h), paths in datasets:
        for seed in SEEDS:
            yield {
                "kind": kind,
                "job": {
                    "seed": seed,
                    "family": family,
                    "width": w,
                    "height": h,
                    "pictures": [str(p) for p in paths],
                },
                "pictures": [checksum(p) for p in paths],
            }


def name(kind, job):
    return f"{kind}-{job['family']}-{job['seed']}"


def measure(scratch, task):
    job = task["job"]
    result, cost = host.execute(job, LIMIT, BIN)
    # File paths remain in the private job process. The archive uses image hashes.
    item = {
        "kind": task["kind"],
        "job": {k: v for k, v in job.items() if k != "pictures"},
        "pictures": task["pictures"],
        "cost": cost,
        "result": result,
    }
    if result is not None:
        item["digest"] = runner.digest(result)
    key = name(task["kind"], job)
    runner.save(scratch / (key + ".json.gz"), item)
    print(key, "exit", cost.get("exit"), "cpu_us", cost.get("cpu_us"), flush=True)
    return result is not None


def provenance(workers):
    data = host.metadata(workers, LIMIT)
    paths = [
        HERE / "PLAN.md",
        Path(__file__),
        HERE / "circuit.rs",
        LAB / "examples/relay_transfer.rs",
        LAB / "sensor_adaptation/receptors.rs",
        LAB / "sensor_adaptation/results/observations.json.gz",
    ]
    data.update(
        binary=checksum(BIN),
        build="cargo build --offline --locked --release --example relay_transfer",
    )
    for p in paths:
        data["source"][str(p.relative_to(LAB.parents[1]))] = checksum(p)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=6)
    args = parser.parse_args()
    args.folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    metadata = provenance(args.workers)
    runner.save(args.folder / "manifest.json.gz", metadata)
    with TemporaryDirectory() as tmp, ThreadPoolExecutor(args.workers) as pool:
        tasks = list(task_rows(Path(tmp), args.private))
        outcomes = list(pool.map(lambda task: measure(args.folder, task), tasks))
    check(checksum(BIN) == metadata["binary"], "changed native host")
    check(all(outcomes), "failed native histories")
    print(len(outcomes), "paired circuit jobs completed")


if __name__ == "__main__":
    main()
