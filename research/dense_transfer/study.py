"""Fresh crossed starts for contact density and shared input sites."""

import argparse
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from density_links.study import BIN, CORE, LAB
from link_learning.schedule import request as reference
from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
CONFIG = {"ref": (64, False), "matched": (64, True), "candidate": (128, True)}


def design():
    for group, offset in (("one", 0), ("two", 10)):
        for ds, df, overlap, model in product(range(1, 4), range(1, 3), (4, 0, 8), CONFIG):
            seed, family = 81500 + offset + ds, 8180 + offset + df
            for arm in (
                ("learn", "frozen", "scramble") if overlap and model == "candidate" else ("learn",)
            ):
                k, norm = CONFIG[model]
                yield {
                    "id": f"{group}-{seed}-{family}-{overlap}-{model}-{arm}",
                    "group": group,
                    "seed": seed,
                    "family": family,
                    "overlap": overlap,
                    "model": model,
                    "arm": arm,
                    "n": 256,
                    "m": k * 256,
                    "norm": norm,
                }


def request(s):
    overlap = s["overlap"]
    job, tags = reference(s["seed"], s["family"], s["arm"], overlap)
    job.update(n=s["n"], contacts=s["m"], normalized=s["norm"])
    # Shared sites are last in every group, also in the first alternative.
    for frame in job["frames"]:
        if frame["cut"]:
            frame["cut"] = frame["cut"][: 16 - overlap]
    return job, tags


def run(folder, s):
    job, _ = request(s)
    rec = {"spec": s, "request_sha": lab.digest(job)}
    try:
        out, cost = lab.execute(job)
        if not cost.get("reason"):
            rec.update(result=out, output_sha=lab.digest(out))
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(folder / (s["id"] + ".json.gz"), dict(**rec, cost=cost))
    return s["id"], cost


def stage(folder, workers):
    folder.mkdir(parents=True)
    jobs = list(design())
    files = [
        HERE / "PLAN.md",
        HERE / "study.py",
        LAB / "density_links/study.py",
        LAB / "examples/density_links.rs",
        LAB / "link_learning/schedule.py",
        LAB / "neural_scaling/runner.py",
        LAB / "temporal_access/study.py",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    manifest = {
        "jobs": jobs,
        "binary": checksum(BIN),
        "workers": workers,
        "backend": "CPU",
        "build": "cargo build --offline --locked --release --example density_links",
        "binary_note": "Existing executable. Source hashes describe the worktree at launch.",
        "python": platform.python_version(),
        "machine": platform.machine(),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "commits": {
            repo: subprocess.check_output(
                ["git", "-C", CORE.parent / repo, "rev-parse", "HEAD"], text=True
            ).strip()
            for repo in lab.REPOS
        },
        "source": {str(f.relative_to(CORE.parent)): checksum(f) for f in files},
        "address_limit_mib": 2048,
        "wall_limit_s": 90,
    }
    lab.save(folder / "manifest.json.gz", manifest)
    lab.BIN = BIN
    costs = {}
    with ThreadPoolExecutor(workers) as pool:
        for i, (label, cost) in enumerate(pool.map(lambda s: run(folder, s), jobs), 1):
            costs[label] = cost
            if i % 12 == 0 or cost.get("reason"):
                print(i, label, cost, flush=True)
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(len(costs), "runs", len(failed), "failures", flush=True)
    if failed or len(costs) != len(jobs) or checksum(BIN) != manifest["binary"]:
        raise RuntimeError("see failures and binary checksum")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    args = p.parse_args()
    stage(args.folder, args.workers)
