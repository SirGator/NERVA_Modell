"""Exploratory high-mass test on the detail-only task after LR-0090-E."""

import argparse
import csv
import itertools
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm0 import host
from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

from .analysis import measures
from .stimuli import pack
from .study import BIN, HERE, LAB, LIMIT, material, shape

DEST = HERE / "results/detail_stream"
SEEDS = (90271, 90272, 90273)
FAMILIES = (90281, 90282, 90283)


def job(family, seed, continuous):
    settings = material("detail_fine", family)
    if continuous:
        physical = pack(
            family, 16, True, exclusive=0, train_repetitions=4, pulses_per_address=2
        )
        rng = random.Random(family ^ 0x900E32)
        settings["train"] = []
        for i in range(0, len(physical.exposure), 4):
            block = sorted(physical.exposure[i : i + 4], key=lambda s: s.scene)
            for scene in rng.sample(range(4), 4):
                settings["train"].extend(f.pulses for f in block[scene].frames)
    return {
        **settings,
        "seed": seed,
        "training_period": 4000 if continuous else 24000,
        "mass_tenths": 210,
        "shapes": [shape(str(n), n, local=True) for n in (96, 384)],
    }


def measure(case):
    seed, family, continuous = case
    settings = job(family, seed, continuous)
    data, cost = host.execute(settings, LIMIT, BIN)
    check(data is not None, f"detail stream failed {case}: {cost}")
    pairs = []
    for location, k in (("sensor", 0), ("receiver", 2)):
        base = data["frontend"]
        refs, tests = ([s[k] for s in base[part]] for part in ("references", "probes"))
        pairs.extend(
            measures(
                refs, tests, 768, {"location": location, "cells": 768, "arm": "frozen"}
            )
        )
    for cfg in data["configurations"]:
        cells = cfg["shape"]["cells"]
        check(cfg["shape"]["local"], "layout changed")
        for arm in cfg["arms"]:
            check(arm["inventory"]["projection"] == cells * 96, "projection changed")
            tags = {"location": "cortex", "cells": cells, "arm": arm["name"]}
            pairs.extend(measures(arm["references"], arm["probes"], cells, tags))
    return {
        "identity": [seed, family, continuous],
        "input_sha": runner.digest(settings),
        "native_sha": runner.digest(data),
        "metrics": pairs,
        "cost": cost,
    }


def dataset():
    with ThreadPoolExecutor(6) as pool:
        records = list(
            pool.map(measure, itertools.product(SEEDS, FAMILIES, (False, True)))
        )
    paths = (
        Path(__file__),
        HERE / "DETAIL.md",
        HERE / "native.rs",
        HERE / "study.py",
        HERE / "stimuli.py",
        HERE / "analysis.py",
        LAB / "examples/representation_capacity.rs",
    )
    return {
        "source": {str(p.relative_to(LAB)): checksum(p) for p in paths},
        "binary": checksum(BIN),
        "records": records,
    }


def report(data):
    for path, digest in data["source"].items():
        check(checksum(LAB / path) == digest, f"changed source: {path}")
    observations = []
    for r in data["records"]:
        seed, family, continuous = r["identity"]
        observations.extend(
            {**x, "continuous": continuous, "seed": seed, "family": family}
            for x in r["metrics"]
        )
    conditions = {
        (x["location"], x["cells"], x["arm"], x["continuous"], x["mode"])
        for x in observations
    }
    groups = []
    for place, size, arm, fast, mode in sorted(conditions):
        rows = [
            r
            for r in observations
            if (r["location"], r["cells"], r["arm"], r["continuous"], r["mode"])
            == (place, size, arm, fast, mode)
        ]
        point = interval(crossed(rows, lambda r: r["assigned"] / r["probes"]))
        groups.append(
            {
                "location": place,
                "cells": size,
                "arm": arm,
                "continuous": fast,
                "mode": mode,
                "correct": sum(r["assigned"] for r in rows),
                "active": sum(r["active"] for r in rows),
                "probes": sum(r["probes"] for r in rows),
                "codes": sum(r["probe_codes"] for r in rows) / len(rows),
                **point,
            }
        )
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--collect", action="store_true")
    mode.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    path = DEST / "observations.json.gz"
    if args.collect:
        series = dataset()
        DEST.mkdir(parents=True, exist_ok=False)
        runner.save(path, series)
        write(DEST / "groups.csv", report(series))
    original = runner.load(path)
    with TemporaryDirectory() as tmp:
        table = Path(tmp) / "groups.csv"
        write(table, report(original))
        check(table.read_bytes() == (DEST / "groups.csv").read_bytes(), "changed table")
    with (DEST / "groups.csv").open() as f:
        check(len(list(csv.DictReader(f))) == 36, "groups missing")
    if args.replay:
        again = dataset()
        keys = ("identity", "input_sha", "native_sha", "metrics")

        def compact(d):
            return [[r[k] for k in keys] for r in d["records"]]

        check(compact(original) == compact(again), "native replay changed")
    print(
        "Verified", len(original["records"]), "detail-only stream histories", flush=True
    )


if __name__ == "__main__":
    main()
