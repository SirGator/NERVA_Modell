"""Paired resolution, mass, layout, and developmental-stream experiments."""

import argparse
import itertools
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ndm0 import host
from ndm_choice.analysis import check
from neural_scaling import runner
from temporal_access.study import checksum

from .stimuli import pack

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BIN = LAB / "target/release/examples/representation_capacity"
LIMIT = 240
MASSES = (105, 210, 315, 420)


def shape(name, cells, coarse_degree=48, local=False, matched_degree=False):
    return {
        "name": name,
        "cells": cells,
        "coarse_degree": coarse_degree,
        "local": local,
        "matched_degree": matched_degree,
    }


A, B, C, D = (
    shape("A", 24),
    shape("B", 24),
    shape("C", 96),
    shape("D", 96),
)
E, F, G = (
    shape("E", 96, local=True),
    shape("F", 96, local=True),
    shape("G", 384, local=True),
)
FIXED = (
    shape("B_fixed_degree", 24, matched_degree=True),
    shape("D_fixed_degree", 96, matched_degree=True),
)
CASES = {
    "coarse": (
        8,
        False,
        2,
        24_000,
        False,
        (A, C, shape("A_dense", 24, 384), shape("C_fixed_total", 96, 12)),
    ),
    "copy": (16, False, 2, 24_000, False, (B, D, *FIXED)),
    "fine": (16, True, 2, 24_000, False, (B, D, E, *FIXED)),
    "detail_coarse": (8, False, 0, 24_000, False, (A, C)),
    "detail_fine": (16, True, 0, 24_000, False, (B, D, E)),
    "timing": (16, True, 2, 4_000, False, (E,)),
    "variety": (16, True, 2, 24_000, True, (E,)),
    "stream": (16, True, 2, 4_000, True, (F, G)),
}


def design(stage, mass=None):
    if stage == "pilot":
        seeds, families = (90201, 90202), (90211, 90212)
        names = ("coarse", "fine")
        masses = MASSES
    else:
        seeds, families = range(90221, 90225), range(90231, 90235)
        names = tuple(CASES)
        masses = (mass,)
    return itertools.product(names, seeds, families, masses)


def material(name, family):
    width, detail, exclusive, period, varied, shapes = CASES[name]
    images = pack(
        family,
        width,
        detail,
        exclusive=exclusive,
        train_repetitions=4,
        pulses_per_address=2,
    )
    by_block = [
        sorted(images.exposure[i : i + 4], key=lambda s: s.scene)
        for i in range(0, 16, 4)
    ]
    rng = random.Random(family ^ 0x900E32)
    train = []
    for block in by_block:
        for i in rng.sample(range(4), 4):
            episode = (block if varied else by_block[0])[i]
            train.extend(f.pulses for f in episode.frames)
    refs = [[f.pulses for f in episode.frames] for episode in images.references]
    probes = [[f.pulses for f in episode.frames] for episode in images.probes]
    expected = [s.scene for s in images.probes]
    check(expected == [r.scene for r in images.references], "reference mapping")
    return {
        "width": width,
        "training_period": period,
        "train": train,
        "references": refs,
        "probes": probes,
        "shapes": shapes,
        "learn": True,
    }


def run_one(dest, case, stage):
    name, seed, family, mass = case
    settings = material(name, family)
    if stage == "pilot":
        settings["learn"] = False
    settings["mass_tenths"] = mass
    native, cost = host.execute({**settings, "seed": seed}, LIMIT, BIN)
    row = {
        "name": name,
        "seed": seed,
        "family": family,
        "mass": mass,
        "inputs": runner.digest(settings),
        "result": native,
        "sha": runner.digest(native),
        "cost": cost,
    }
    runner.save(dest / f"{name}-{seed}-{family}-{mass}.json.gz", row)
    print(*case, "exit", cost.get("exit"), "cpu_us", cost.get("cpu_us"), flush=True)
    return native is not None


def metadata(stage, workers):
    result = host.metadata(workers, LIMIT)
    result.update(
        stage=stage,
        binary=checksum(BIN),
        build="cargo build --offline --locked --release --example representation_capacity",
    )
    for path in (
        Path(__file__),
        HERE / "PLAN.md",
        HERE / "native.rs",
        HERE / "stimuli.py",
        LAB / "examples/representation_capacity.rs",
        LAB / "activity_regulation/circuit.rs",
        LAB / "relay_transfer/circuit.rs",
    ):
        result["source"][str(path.relative_to(LAB.parents[1]))] = checksum(path)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("pilot", "confirm"))
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=8)
    parser.add_argument("--selection", type=Path)
    args = parser.parse_args()
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    manifest = metadata(args.stage, args.workers)
    selection = runner.load(args.selection) if args.selection else None
    check(
        args.stage != "confirm" or (selection and selection["mass"] in MASSES),
        "missing pilot",
    )
    manifest["selection"] = selection
    runner.save(args.out / "manifest.json.gz", manifest)
    with ThreadPoolExecutor(args.workers) as pool:
        assignments = design(args.stage, selection and selection["mass"])
        outcomes = list(
            pool.map(lambda case: run_one(args.out, case, args.stage), assignments)
        )
    check(all(outcomes), "incomplete native runs")
    check(checksum(BIN) == manifest["binary"], "native binary changed")


if __name__ == "__main__":
    main()
