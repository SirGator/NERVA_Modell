"""Cross the same physical starts. Decisions and subsets stay outside the native process."""

import argparse
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from dense_transfer.study import CORE, LAB, request
from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
BIN = LAB / "target/release/examples/flow_control"
SERIES = {
    "calibration": (range(84091, 84094), range(8491, 8493)),
    "one": (range(84001, 84007), range(8401, 8405)),
    "two": (range(84011, 84017), range(8411, 8415)),
}
SIDES = {"out": ("Outgoing",), "in": ("Incoming",), "both": ("Outgoing", "Incoming")}


def conditions(group, picks):
    if group == "calibration":
        for side, cap, protect in product(SIDES, (1.0, 1.5, 2.0, 3.0), (0, 1)):
            yield 4, side, cap, protect, 6, "learn"
        for side in ("base", "sparse", "depress"):
            yield 4, side, 0.0, 0, 6, "learn"
    else:
        for o in (0, 4, 8):
            yield o, "base", 0.0, 0, 6, "learn"
            yield o, "out", *picks["out"], 6, "learn"
        for x in ("in", "both"):
            yield 4, x, *picks[x], 6, "learn"
        for arm in ("frozen", "scramble"):
            yield 4, "out", *picks["out"], 6, arm
        for side in ("sparse", "depress"):
            yield 4, side, 0.0, 0, 6, "learn"
        for t in (1, 22):
            yield 4, "out", *picks["out"], t, "learn"


def design(group, picks=None):
    if group == "archive":
        for seed, fam in ((81501, 8181), (81511, 8191)):
            for o, side in product((0, 4, 8), ("base", "sparse")):
                yield spec(group, seed, fam, o, side, 0.0, 0, 6, "learn")
        return
    for (o, side, c, p, t, arm), (seed, fam) in product(
        conditions(group, picks), product(*SERIES[group])
    ):
        yield spec(group, seed, fam, o, side, c, p, t, arm)


def spec(group, seed, fam, o, side, cap, protect, every, arm):
    key = f"{group}-{seed}-{fam}-{o}-{side}-{cap:g}-{protect}-{every}-{arm}"
    return {
        "id": key,
        "group": group,
        "seed": seed,
        "family": fam,
        "overlap": o,
        "model": side,
        "arm": arm,
        "n": 256,
        "m": 16384 if side == "sparse" else 32768,
        "norm": side != "sparse",
        "factor": cap,
        "protect": protect,
        "every": every,
    }


def task(s):
    job, _ = request(s)
    limits = [
        {"side": x, "factor": s["factor"], "protected_fraction": s["protect"], "every": s["every"]}
        for x in SIDES.get(s["model"], ())
    ]
    return {"job": job, "limits": limits, "depression": s["model"] == "depress"}


def run(folder, s):
    data = task(s)
    record = {"spec": s, "input": lab.digest(data), "request_sha": lab.digest(data["job"])}
    try:
        out, cost = lab.execute(data)
        if not cost.get("reason"):
            record.update(
                result=out["native"],
                budget=out["budget"],
                output=lab.digest(out),
                output_sha=lab.digest(out["native"]),
            )
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(folder / (s["id"] + ".json.gz"), dict(**record, cost=cost))
    return s["id"], cost


def manifest(jobs, workers):
    files = [
        *HERE.glob("*.py"),
        *HERE.glob("*.md"),
        LAB / "examples/flow_control.rs",
        LAB / "examples/density_links.rs",
        LAB / "dense_transfer/study.py",
        LAB / "dense_transfer/analysis.py",
        LAB / "density_links/analysis.py",
        LAB / "link_learning/schedule.py",
        LAB / "link_learning/analysis.py",
        LAB / "link_learning/effects.py",
        LAB / "neural_scaling/runner.py",
        LAB / "neural_scaling/fit_models.py",
        LAB / "temporal_access/study.py",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    return {
        "jobs": jobs,
        "commits": {
            r: subprocess.check_output(
                ["git", "-C", CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "binary": checksum(BIN),
        "source": {str(x.relative_to(CORE.parent)): checksum(x) for x in files},
        "backend": "CPU",
        "workers": workers,
        "python": platform.python_version(),
        "machine": platform.machine(),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "build": "cargo build --offline --locked --release --example flow_control",
        "address_limit_mib": 2048,
        "wall_limit_s": 90,
    }


def stage(folder, group, workers, picks):
    folder.mkdir(parents=True)
    jobs = list(design(group, picks))
    meta = manifest(jobs, workers)
    lab.save(folder / "manifest.json.gz", meta)
    lab.BIN = BIN
    with ThreadPoolExecutor(workers) as pool:
        costs = {}
        for i, (name, cost) in enumerate(pool.map(lambda s: run(folder, s), jobs), 1):
            costs[name] = cost
            if i % 48 == 0:
                print(i, len(jobs), group, flush=True)
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(group, len(costs), "runs", len(failed), "failures", flush=True)
    if failed or len(costs) != len(jobs) or checksum(BIN) != meta["binary"]:
        raise RuntimeError("see failure log and binary hash")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("groups", nargs="+", choices=["archive", *SERIES])
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--picks", type=Path)
    args = parser.parse_args()
    for group in args.groups:
        stage(args.folder / group, group, args.workers, lab.load(args.picks) if args.picks else None)
