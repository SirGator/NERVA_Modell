"""Run independent physical inputs on a native homogeneous graph."""

import argparse
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from neural_scaling import runner as lab
from temporal_access.study import checksum

from .schedule import request

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
CORE = LAB.parents[1] / "NERVA"
BIN = LAB / "target/release/examples/link_learning"
EXTRA = {
    "overlap1": (range(80601, 80607), range(8601, 8604)),
    "overlap2": (range(80611, 80617), range(8611, 8614)),
}
COMMON = {
    "common1": (range(80701, 80707), range(8701, 8704)),
    "common2": (range(80711, 80717), range(8711, 8714)),
}
SERIES = {
    **COMMON,
    **EXTRA,
    "one": (range(80501, 80509), range(8501, 8505)),
    "two": (range(80511, 80519), range(8511, 8515)),
}
ARMS = ("learn", "frozen", "scramble", "break0", "break1", "break2", "swap1", "swap2")


def design(group):
    if group in COMMON:
        variants = list(product(("all", "exclusive", "reduced"), ("all", "exclusive"), ("learn",)))
        variants.extend([("exclusive", "exclusive", a) for a in ("scramble", "frozen")])
        for seed, family, (train, test, arm) in product(*COMMON[group], variants):
            yield {
                "id": f"{group}-{seed}-{family}-{train}-{test}-{arm}",
                "group": group,
                "seed": seed,
                "family": family,
                "arm": arm,
                "overlap": 4,
                "input_only": False,
                "train": train,
                "test": test,
            }
        return
    if group in EXTRA:
        for seed, family, (n, initial), arm in product(
            *EXTRA[group], [(0, False), (4, True), (8, True), (4, False), (8, False)], ARMS[:3]
        ):
            yield {
                "id": f"{group}-{seed}-{family}-{n}-{int(initial)}-{arm}",
                "group": group,
                "seed": seed,
                "family": family,
                "arm": arm,
                "overlap": n,
                "input_only": initial,
            }
        return
    for seed, family, arm in product(*SERIES[group], ARMS):
        yield {
            "id": f"{group}-{seed}-{family}-{arm}",
            "group": group,
            "seed": seed,
            "family": family,
            "arm": arm,
        }


def run(folder, s):
    job, _ = request(
        s["seed"],
        s["family"],
        s["arm"],
        s.get("overlap", 0),
        s.get("input_only", False),
        s.get("train", "all"),
        s.get("test", "all"),
    )
    record = {"spec": s, "request_sha": lab.digest(job)}
    try:
        out, cost = lab.execute(job)
        record.update(result=out, output_sha=lab.digest(out))
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(folder / (s["id"] + ".json.gz"), dict(**record, cost=cost))
    return s["id"], cost


def stage(folder, group, workers):
    folder.mkdir(parents=True)
    jobs = list(design(group))
    lab.BIN = BIN
    files = [
        HERE / "PLAN.md",
        HERE / "PILOT.md",
        HERE / "OVERLAP.md",
        HERE / "COMMON.md",
        *HERE.glob("*.py"),
        LAB / "examples/link_learning.rs",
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
        "commits": {
            repo: subprocess.check_output(
                ["git", "-C", CORE.parent / repo, "rev-parse", "HEAD"], text=True
            ).strip()
            for repo in lab.REPOS
        },
        "binary": checksum(BIN),
        "source": {str(p.relative_to(CORE.parent)): checksum(p) for p in files},
        "backend": "CPU",
        "workers": workers,
        "python": platform.python_version(),
        "machine": platform.machine(),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "build": "cargo build --offline --locked --release --example link_learning",
        "address_limit_mib": 2048,
        "wall_limit_s": 90,
    }
    lab.save(folder / "manifest.json.gz", manifest)
    with ThreadPoolExecutor(workers) as pool:
        costs = dict(pool.map(lambda s: run(folder, s), jobs))
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(group, len(costs), "runs", len(failed), "failures", flush=True)
    if failed or len(costs) != len(jobs) or checksum(BIN) != manifest["binary"]:
        raise RuntimeError("see failures and binary checksum")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("groups", nargs="+", choices=SERIES)
    p.add_argument("--workers", type=int, default=5)
    opts = p.parse_args()
    for group in opts.groups:
        stage(opts.folder / group, group, opts.workers)
