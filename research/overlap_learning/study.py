"""CPU batch scheduler. Resolve the matching parameters using activity only."""

import argparse
import csv
import gzip
import platform
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from neural_scaling import runner as lab
from selectivity.tables import write
from temporal_access.study import checksum

from .schedule import GAINS, LEVELS, design, request

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
CORE = LAB.parents[1] / "NERVA"
BIN = LAB / "target/release/examples/overlap_learning"
OLD = LAB / "link_learning/results/overlap1/runs.csv.gz"


def check(ok, details):
    if not ok:
        raise ValueError(details)


def run(folder, spec):
    job, _ = request(spec)
    record = {"spec": spec, "request_sha": lab.digest(job)}
    try:
        out, cost = lab.execute(job)
        record.update(result=out, output_sha=lab.digest(out))
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(folder / (spec["id"] + ".json.gz"), dict(**record, cost=cost))
    return spec["id"], cost


def stage(folder, series, workers, matches=None):
    folder.mkdir(parents=True)
    jobs = list(design(series, matches))
    lab.BIN = BIN
    files = [
        HERE / "PLAN.md",
        *HERE.glob("*.py"),
        LAB / "examples/overlap_learning.rs",
        LAB / "link_learning/schedule.py",
        OLD,
        LAB / "neural_scaling/runner.py",
        LAB / "neural_scaling/fit_models.py",
        LAB / "temporal_access/study.py",
        LAB / "selectivity/tables.py",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    manifest = {
        "jobs": jobs,
        "matches": matches,
        "commits": {
            repo: subprocess.check_output(
                ["git", "-C", CORE.parent / repo, "rev-parse", "HEAD"], text=True
            ).strip()
            for repo in lab.REPOS
        },
        "source": {str(f.relative_to(CORE.parent)): checksum(f) for f in files},
        "binary": checksum(BIN),
        "backend": "CPU",
        "python": platform.python_version(),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "build": "cargo build --offline --locked --release --jobs 3 --example overlap_learning",
        "workers": workers,
        "wall_limit_s": 90,
        "address_limit_mib": 2048,
    }
    lab.save(folder / "manifest.json.gz", manifest)
    with ThreadPoolExecutor(workers) as pool:
        costs = dict(pool.map(lambda s: run(folder, s), jobs))
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(series, len(costs), "runs", len(failed), "failures", flush=True)
    check(
        not failed and len(costs) == len(jobs) and checksum(BIN) == manifest["binary"],
        "technical gate",
    )


def verify_bridge(folder):
    with gzip.open(OLD, "rt") as fp:
        old = {r["id"]: r["output"] for r in csv.DictReader(fp)}
    for s in design("bridge"):
        name = f"overlap1-80601-8601-{s['k']}-{int(s['geometry'] == 'x')}-learn"
        record = lab.load(folder / (s["id"] + ".json.gz"))
        check(lab.digest(record["result"]) == record["output_sha"] == old[name], name)


def activity(out, tags):
    rows = []
    for e, tag in zip(out["events"], tags, strict=True):
        if tag and tag[:2] == (4, 0) and tag[-1] == "clean":
            active = len({j for us, j in e["spikes"] if us in (2500, 4000, 5500)})
            rows.append((active, int(active == 0), int(active >= 64)))
    check(len(rows) == 4, "activity")
    return tuple(map(sum, zip(*rows, strict=True)))


def match(folder, dest):
    groups = defaultdict(list)
    for s in design("calibration"):
        job, tags = request(s)
        record = lab.load(folder / (s["id"] + ".json.gz"))
        check(
            lab.digest(job) == record["request_sha"]
            and lab.digest(record["result"]) == record["output_sha"],
            "record",
        )
        groups[s["arm"], s["k"], s["plus"]].append(activity(record["result"], tags))
    values = {
        k: [mean(x) / d for x, d in zip(zip(*a, strict=True), (1024, 4, 4), strict=True)]
        for k, a in groups.items()
    }
    curves, chosen = [], {}
    for label in [*map(str, LEVELS), "local"]:
        k = 4 if label == "local" else int(label)
        target = values["local", 4, 55] if label == "local" else values["pair", 0, 37]
        distances = {}
        for g in GAINS:
            point = values["pair", k, g]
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
    print("activity calibration", chosen, flush=True)
    return chosen


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("series", nargs="+", choices=["bridge", "calibration", "screen", "one", "two"])
    p.add_argument("--workers", type=int, default=5)
    args = p.parse_args()
    for series in args.series:
        directory = args.folder / series
        gains = (
            None if series in ("bridge", "calibration") else lab.load(args.folder / "matched.json")
        )
        stage(directory, series, args.workers, gains)
        if series == "bridge":
            verify_bridge(directory)
        if series == "calibration":
            match(directory, args.folder)
