"""Reproduce the budget-matched LR-0090-C exposure and probe design."""

import argparse
import itertools
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from lateral_inhibition.study import load_desktop
from ndm0 import host
from ndm_choice.analysis import check
from neural_scaling import runner
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BIN = LAB / "target/release/examples/ensemble_specialization"
DOSES = (18, 30, 45)
LIMIT = 150
SCREEN = ((91001, 91002, 91003), (90901, 90902, 90903))
CONFIRM = (tuple(range(91011, 91017)), tuple(range(90911, 90916)))
DESKTOP = tuple(range(90091, 90095))


def design(stage, dose=None):
    seeds, raster = SCREEN if stage == "screen" else CONFIRM
    arms = DOSES if stage == "screen" else (dose,)
    for seed, family, d in itertools.product(seeds, raster, arms):
        yield "raster", seed, family, d
    if stage == "confirm":
        for seed, family in itertools.product(seeds, DESKTOP):
            yield "desktop", seed, family, dose


def pictures(root, family, side, trials):
    rng = random.Random(family)
    sample = rng.sample(range(64), k=20)
    common = [(loc, rng.randrange(3)) for loc in sample[:12]]
    unique = [
        [(loc, rng.randrange(3)) for loc in sample[12 + 2 * c : 14 + 2 * c]]
        for c in range(4)
    ]
    free = sorted(set(range(64)) - set(sample))
    perturbations = rng.sample(list(itertools.combinations(free, 2)), trials * 4 + 8)

    def frame(key, scene, noise):
        pixels = np.full((64, 3), 88, dtype=np.uint8)
        for loc, channel in common + unique[scene]:
            pixels[loc, channel] = 164
        for loc in noise:
            pixels[loc, (scene + loc + family) % 3] = 113
        grid = pixels.reshape(8, 8, 3)
        # Send physical RGB bytes through the original 8 by 8 sensor.
        height, width = side
        rows = np.arange(height) * 8 // height
        columns = np.arange(width) * 8 // width
        expanded = grid[rows[:, None], columns[None, :]]
        path = root / f"synthetic-{family}-{width}-{height}-{key}.rgb"
        path.write_bytes(expanded.tobytes())
        return path

    schedule = []
    for epoch in range(trials):
        order = rng.sample(range(4), 4)
        for scene in order:
            index = len(schedule)
            schedule.append(frame(index, scene, perturbations[index]))
    rest = perturbations[len(schedule) :]
    references = [frame(f"ref-{c}", c, rest[c]) for c in range(4)]
    probes = [frame(f"probe-{c}", c, rest[c + 4]) for c in range(4)]
    return schedule, references, probes


def materials(root, captures, stage):
    sets = {}
    manifests = []
    for kind, _, family, _ in design(stage, DOSES[0]):
        if (kind, family) in sets:
            continue
        if kind == "raster":
            width = height = 64
            exposure, references, probes = pictures(root, family, (height, width), 16)
        else:
            (width, height), images, capture = load_desktop(captures, family)
            exposure, _, _ = pictures(root, family + 30_000, (height, width), 16)
            references, probes = images[:6], images[6:]
            manifests.append(capture)
        hashes = {
            role: [checksum(path) for path in images]
            for role, images in (
                ("exposure", exposure),
                ("references", references),
                ("probes", probes),
            )
        }
        check(
            not set(hashes["exposure"]).intersection(
                hashes["references"] + hashes["probes"]
            ),
            "exposure contains test frames",
        )
        sets[kind, family] = (
            {
                "width": width,
                "height": height,
                "exposure": list(map(str, exposure)),
                "references": list(map(str, references)),
                "probes": list(map(str, probes)),
            },
            hashes,
        )
    return sets, manifests


def run_one(stage, out, sets, case):
    kind, seed, family, dose = case
    stimuli, hashes = sets[kind, family]
    request = dict(
        **stimuli, seed=seed, family=family, dose=dose, confirm=stage == "confirm"
    )
    native, cost = host.execute(request, LIMIT, BIN)
    report = {
        "kind": kind,
        "seed": seed,
        "family": family,
        "dose": dose,
        "images": hashes,
        "cost": cost,
        "sha": runner.digest(native),
        "result": native,
    }
    runner.save(out / f"{kind}-{seed}-{family}-{dose}.json.gz", report)
    print(*case, "exit", cost.get("exit"), "cpu_us", cost.get("cpu_us"), flush=True)
    return native is not None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("screen", "confirm"))
    parser.add_argument("out", type=Path)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=6)
    args = parser.parse_args()
    choice = None
    if args.stage == "confirm":
        check(args.selection and args.captures, "need frozen selection and captures")
        choice = runner.load(args.selection)
        check(choice["dose"] in DOSES, "wrong choice")
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    with TemporaryDirectory() as tmp, ThreadPoolExecutor(args.workers) as pool:
        sets, captures = materials(Path(tmp), args.captures, args.stage)
        meta = host.metadata(args.workers, LIMIT)
        meta.update(
            stage=args.stage,
            decision=choice,
            binary=checksum(BIN),
            captures=captures,
            build="cargo build --offline --locked --release --example ensemble_specialization",
        )
        for path in (
            HERE / "PLAN.md",
            HERE / "tissue.rs",
            Path(__file__),
            LAB / "examples/ensemble_specialization.rs",
            LAB / "relay_transfer/circuit.rs",
            LAB / "activity_regulation/circuit.rs",
            LAB / "sensor_adaptation/receptors.rs",
        ):
            meta["source"][str(path.relative_to(LAB.parents[1]))] = checksum(path)
        runner.save(args.out / "manifest.json.gz", meta)
        cases = design(args.stage, choice and choice["dose"])
        completion = pool.map(lambda x: run_one(args.stage, args.out, sets, x), cases)
        check(all(list(completion)), "native trial failed")
        check(meta["binary"] == checksum(BIN), "build changed during execution")


if __name__ == "__main__":
    main()
