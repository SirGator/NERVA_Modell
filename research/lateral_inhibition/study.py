"""Generate new paired scenes and run the fixed-budget native trials."""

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
BIN = LAB / "target/release/examples/lateral_inhibition"
SCREEN_NETS = (90001, 90002, 90003)
SCREEN_RASTERS = (9011, 9012, 9013)
TEST_NETS = tuple(range(90011, 90017))
TEST_RASTERS = tuple(range(9021, 9027))
TEST_DESKTOPS = (90081, 90082, 90083, 90084)
REFERENCE = (0, 100, 180)
GRID = tuple(itertools.product((0, 2, 4), (40, 100, 180), (180, 1380)))
WALL_LIMIT = 180


def config(params):
    return dict(zip(("offset", "strength", "delay_us"), params, strict=True))


def params(cfg):
    return tuple(cfg[k] for k in ("offset", "strength", "delay_us"))


def settings(stage, decision=None):
    if stage == "screen":
        return GRID
    chosen = tuple(decision["candidate"])
    check(chosen in GRID and chosen[0] != 0, "invalid heldout selection")
    return tuple(dict.fromkeys((REFERENCE, (0, *chosen[1:]), chosen)))


def design(stage):
    if stage == "screen":
        datasets = (("raster", SCREEN_RASTERS),)
        nets = SCREEN_NETS
    else:
        datasets = (("raster", TEST_RASTERS), ("desktop", TEST_DESKTOPS))
        nets = TEST_NETS
    for kind, families in datasets:
        for family, seed in itertools.product(families, nets):
            yield kind, family, seed


def raster_patterns(root, family):
    rng = random.Random(family)
    locations = rng.sample(range(64), k=19)
    files = []
    for role, scene in itertools.product(("reference", "probe"), range(4)):
        x = np.full((8, 8, 3), 88, dtype=np.uint8)
        for t in locations[:15]:
            x[t // 8, t % 8, (t + family) % 3] = 164
        address = locations[15 + scene]
        x[address // 8, address % 8, family % 3] = 164
        if role == "probe":
            for t in rng.sample([j for j in range(64) if j not in locations], k=2):
                x[t // 8, t % 8, (t + scene) % 3] = 110
        path = root / f"{family}-{role}-{scene}.rgb"
        path.write_bytes(np.repeat(np.repeat(x, 8, axis=0), 8, axis=1).tobytes())
        files.append(path)
    return (64, 64), files


def load_desktop(folder, family):
    source = folder / str(family)
    manifest = runner.load(source / "capture.json")
    check(
        manifest["seed"] == family
        and manifest["dimensions"] == [1280, 800]
        and len(manifest["scenes"]) == 6,
        "unexpected capture",
    )
    files = []
    for role, scene in itertools.product(("reference", "probe"), manifest["scenes"]):
        p = source / f"{scene['state']}-{role}.rgb"
        check(checksum(p) == scene["images"][role]["sha256"], "changed capture")
        files.append(p)
    return (1280, 800), files, manifest


def stage_material(stage, scratch, captures):
    material = {}
    for kind, family, _ in design(stage):
        key = kind, family
        if key in material:
            continue
        if kind == "raster":
            dims, images = raster_patterns(scratch, family)
            manifest = None
        else:
            dims, images, manifest = load_desktop(captures, family)
        material[key] = (dims, images, [checksum(p) for p in images], manifest)
    return material


def run_one(stage, folder, material, configurations, assignment):
    kind, family, seed = assignment
    (width, height), images, sha, _ = material[kind, family]
    input_job = {
        "seed": seed,
        "family": family,
        "width": width,
        "height": height,
        "pictures": list(map(str, images)),
        "configurations": list(map(config, configurations)),
        "witness": (kind == "raster"),
    }
    result, cost = host.execute(input_job, WALL_LIMIT, BIN)
    record = {
        "assignment": assignment,
        "stage": stage,
        "images": sha,
        "cost": cost,
        "result": result,
        "sha": runner.digest(result),
    }
    label = f"{kind}-{family}-{seed}"
    runner.save(folder / (label + ".json.gz"), record)
    print(
        stage, label, "exit", cost.get("exit"), "cpu_us", cost.get("cpu_us"), flush=True
    )
    return result is not None


def provenance(workers, stage, decision, configurations, material):
    result = host.metadata(workers, WALL_LIMIT)
    result.update(
        stage=stage,
        decision=decision,
        settings=configurations,
        binary=checksum(BIN),
        build="cargo build --offline --locked --release --example lateral_inhibition",
        captures=[v[3] for v in material.values() if v[3] is not None],
    )
    sources = (
        HERE / "PLAN.md",
        Path(__file__),
        HERE / "circuit.rs",
        LAB / "examples/lateral_inhibition.rs",
        LAB / "relay_transfer/circuit.rs",
        LAB / "sensor_adaptation/receptors.rs",
    )
    for p in sources:
        result["source"][str(p.relative_to(LAB.parents[1]))] = checksum(p)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("screen", "confirm"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--decision", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=6)
    args = parser.parse_args()
    choice = runner.load(args.decision) if args.decision is not None else None
    if args.stage == "confirm":
        check(
            choice is not None and args.private is not None,
            "confirm needs frozen selection and capture directory",
        )
    variants = settings(args.stage, choice)
    args.folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    with TemporaryDirectory() as tmp, ThreadPoolExecutor(args.workers) as pool:
        material = stage_material(args.stage, Path(tmp), args.private)
        manifest = provenance(args.workers, args.stage, choice, variants, material)
        runner.save(args.folder / "manifest.json.gz", manifest)
        outcomes = list(
            pool.map(
                lambda p: run_one(args.stage, args.folder, material, variants, p),
                design(args.stage),
            )
        )
    check(checksum(BIN) == manifest["binary"], "native host has changed")
    check(all(outcomes), "failed native histories")
    print(len(outcomes), "histories with paired inhibition budgets")


if __name__ == "__main__":
    main()
