"""Exploratory follow-up fixed in REFINE.md using calibration activity alone."""

import argparse
import csv
import gzip
import shutil
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from statistics import mean

from neural_scaling import runner as lab
from selectivity.tables import write
from temporal_access.study import checksum

from .analysis import inspect
from .schedule import LEVELS, design
from .study import BIN, CORE, HERE, check, run

EXTRA = {
    4: range(22, 29),
    6: (23, 25, 27),
    8: (17, 19),
    **{k: (5, 9, 13, 17) for k in (10, 12, 14, 16)},
}


def series_jobs(series, chosen):
    cases = sorted(
        {
            (s["seed"], s["family"])
            for s in design(series, dict.fromkeys([*map(str, LEVELS), "local"], 37))
        }
    )
    if series == "calibration":
        arms = [(k, "pair", gain) for k, options in EXTRA.items() for gain in options]
    else:
        arms = [(4, "fine", chosen["local"])]
        if series == "screen":
            arms.extend((k, "fine_level", chosen[str(k)]) for k in EXTRA)
    for (seed, family), (k, arm, g) in product(cases, arms):
        yield {
            "id": f"fine-{series}-{seed}-{family}-{k}-{arm}-{g}",
            "series": series,
            "seed": seed,
            "family": family,
            "geometry": "all",
            "k": k,
            "arm": arm,
            "plus": g,
        }


def fit(results, dest):
    groups = defaultdict(list)
    for folder in (results, dest):
        with gzip.open(folder / "calibration/runs.csv.gz", "rt") as fp:
            for r in csv.DictReader(fp):
                key = r["arm"], int(r["k"]), int(r["plus"])
                groups[key].append((int(r["active"]), int(r["silent"]), int(r["high"])))
    check(all(len(x) == 6 for x in groups.values()), "calibration group size")
    values = {
        k: [mean(x) / d for x, d in zip(zip(*a, strict=True), (1024, 4, 4), strict=True)]
        for k, a in groups.items()
    }
    curves, chosen = [], {}
    for label in [*map(str, LEVELS), "local"]:
        k = 4 if label == "local" else int(label)
        target = values["local", 4, 55] if label == "local" else values["pair", 0, 37]
        distances = {}
        for (arm, level, g), point in values.items():
            if arm != "pair" or level != k:
                continue
            gap = sum(abs(x - y) for x, y in zip(point, target, strict=True))
            curves.append(
                {
                    "target": label,
                    "k": k,
                    "plus": g,
                    "activity": point[0],
                    "silent": point[1],
                    "high": point[2],
                    "ref_activity": target[0],
                    "ref_silent": target[1],
                    "ref_high": target[2],
                    "gap": gap,
                }
            )
            distances[g] = (gap, abs(g - 37), g)
        chosen[label] = min(distances, key=distances.get)
    write(dest / "calibration.csv", curves)
    lab.save(dest / "matched.json", chosen)
    print("supplementary activity calibration", chosen, flush=True)
    return chosen


def execute(raw, results, workers):
    lab.BIN = BIN
    chosen = None
    for series in ("calibration", "screen", "one", "two"):
        name = "fine-" + series
        folder = raw / name
        folder.mkdir(parents=True)
        jobs = list(series_jobs(series, chosen))
        # Same runner, binary, build, machine and input protocol as the main study.
        manifest = lab.load(raw / "calibration/manifest.json.gz")
        check(checksum(BIN) == manifest["binary"], "binary changed")
        sources = [*HERE.glob("*.py"), HERE / "REFINE.md"]
        manifest["source"].update({str(f.relative_to(CORE.parent)): checksum(f) for f in sources})
        manifest.update(jobs=jobs, matches=chosen, workers=workers)
        lab.save(folder / "manifest.json.gz", manifest)
        with ThreadPoolExecutor(workers) as pool:
            costs = dict(pool.map(lambda s, parent=folder: run(parent, s), jobs))
        failed = {k: v for k, v in costs.items() if v.get("reason")}
        lab.save(folder / "failures.json", failed)
        check(
            not failed and len(costs) == len(jobs) and checksum(BIN) == manifest["binary"],
            "technical gate",
        )
        tables = defaultdict(list)
        for job in jobs:
            inspect(job, lab.load(folder / (job["id"] + ".json.gz")), tables)
        dest = results / "fine" / series
        dest.mkdir(parents=True, exist_ok=True)
        for key, rows in tables.items():
            write(dest / (key + ".csv.gz"), rows)
        shutil.copyfile(folder / "manifest.json.gz", dest / "manifest.json.gz")
        print(name, len(jobs), "runs", flush=True)
        if series == "calibration":
            chosen = fit(results, dest.parent)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("results", type=Path)
    p.add_argument("--workers", type=int, default=5)
    opts = p.parse_args()
    execute(opts.raw, opts.results, opts.workers)
