"""Run paired local-excitability experiments with independent test frames."""

import argparse
import itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from lateral_inhibition.study import load_desktop, raster_patterns
from ndm0 import host
from ndm_choice.analysis import check
from neural_scaling import runner
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BIN = LAB / "target/release/examples/activity_regulation"
RATES = (4, 8, 16)
SCREEN_NETS = (90101, 90102, 90103)
SCREEN_RASTER = (9031, 9032, 9033)
TEST_NETS = tuple(range(90111, 90117))
TEST_RASTER = tuple(range(9041, 9047))
TEST_DESKTOP = (90091, 90092, 90093, 90094)
WALL_LIMIT = 240


def design(stage):
    if stage == "screen":
        families = (("raster", SCREEN_RASTER),)
        seeds = SCREEN_NETS
    else:
        families = (("raster", TEST_RASTER), ("desktop", TEST_DESKTOP))
        seeds = TEST_NETS
    for kind, names in families:
        for family, seed in itertools.product(names, seeds):
            yield kind, family, seed


def material(stage, tmp, captures):
    data = {}
    for kind, family, _ in design(stage):
        key = kind, family
        if key in data:
            continue
        if kind == "raster":
            dims, images = raster_patterns(tmp, family)
            manifest = None
        else:
            dims, images, manifest = load_desktop(captures, family)
        data[key] = (dims, images, [checksum(p) for p in images], manifest)
    return data


def measure(stage, dest, items, rates, assignment):
    kind, family, seed = assignment
    (width, height), pictures, digests, _ = items[kind, family]
    job = {
        "seed": seed,
        "family": family,
        "width": width,
        "height": height,
        "pictures": list(map(str, pictures)),
        "rates": rates,
        "shuffled": stage == "confirm",
    }
    native, cost = host.execute(job, WALL_LIMIT, BIN)
    record = {
        "stage": stage,
        "assignment": assignment,
        "images": digests,
        "cost": cost,
        "result": native,
        "sha": runner.digest(native),
    }
    runner.save(dest / f"{kind}-{family}-{seed}.json.gz", record)
    print(
        stage,
        kind,
        family,
        seed,
        "exit",
        cost.get("exit"),
        "cpu_us",
        cost.get("cpu_us"),
        flush=True,
    )
    return native is not None


def provenance(workers, stage, rates, selection, items):
    data = host.metadata(workers, WALL_LIMIT)
    data.update(
        stage=stage,
        rates=rates,
        selection=selection,
        binary=checksum(BIN),
        build="cargo build --offline --locked --release --example activity_regulation",
        captures=[v[3] for v in items.values() if v[3] is not None],
    )
    sources = (
        HERE / "PLAN.md",
        Path(__file__),
        HERE / "circuit.rs",
        LAB / "examples/activity_regulation.rs",
        LAB / "lateral_inhibition/study.py",
        LAB / "relay_transfer/circuit.rs",
        LAB / "sensor_adaptation/receptors.rs",
    )
    for p in sources:
        data["source"][str(p.relative_to(LAB.parents[1]))] = checksum(p)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("screen", "confirm"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=6)
    args = parser.parse_args()
    choice = None
    rates = RATES
    if args.stage == "confirm":
        check(
            args.selection and args.private,
            "confirmation requires frozen choice and captures",
        )
        choice = runner.load(args.selection)
        check(choice["rate"] in RATES, "wrong study choice")
        rates = (choice["rate"],)
    args.folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    with TemporaryDirectory() as arbitrary, ThreadPoolExecutor(args.workers) as pool:
        items = material(args.stage, Path(arbitrary), args.private)
        data = provenance(args.workers, args.stage, rates, choice, items)
        runner.save(args.folder / "manifest.json.gz", data)
        completed = list(
            pool.map(
                lambda row: measure(args.stage, args.folder, items, rates, row),
                design(args.stage),
            )
        )
    check(all(completed), "failed native histories")
    check(checksum(BIN) == data["binary"], "native host changed")
    print(len(completed), "paired cases completed")


if __name__ == "__main__":
    main()
