"""Generate paired physical configurations and execute the native host."""

import argparse
import platform
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from aesm_paths.study import CORE, LAB, run
from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
HOST = LAB / "examples/action_loop.rs"
SERIES = {
    "one": (range(84101, 84107), range(8411, 8414)),
    "two": (range(84201, 84207), range(8421, 8424)),
}


def base(seed, family):
    rng = random.Random(family)
    sites = rng.sample(range(192), 64)
    return {
        "seed": seed,
        "sensors": [sites[i : i + 16] for i in range(0, 64, 16)],
        "coupling": rng.sample(range(4), 4),
        "learning": True,
        "drive": True,
        "adaptation": True,
        "blocked": False,
        "feedback_us": 2000,
        "axes": [0, 1, 0, 1],
        "playback": None,
        "habituation": True,
    }


def paired(job, family, tape):
    rng = random.Random((job["seed"] << 20) + family)
    shuffled = []
    for i in range(4):
        times = [t for t, d in tape if (t - 1) // 1280000 == i]
        dirs = [d for t, d in tape if (t - 1) // 1280000 == i]
        rng.shuffle(dirs)
        shuffled.extend([t, d] for t, d in zip(times, dirs, strict=True))
    bare = dict(job, habituation=False)
    return {
        "frozen": dict(bare, learning=False),
        "quiet": dict(bare, drive=False),
        "blocked": dict(bare, blocked=True),
        "late": dict(bare, feedback_us=9000),
        "mirror": dict(bare, coupling=[v ^ 1 for v in job["coupling"]]),
        "aa": dict(bare, axes=[0] * 4),
        "brief": dict(bare, axes=[0, 1] * 8),
        "no_adapt": dict(job, adaptation=False),
        "yoked": dict(bare, playback=tape),
        "foreign": dict(bare, playback=shuffled),
        "passive": dict(bare, drive=False, playback=tape),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=5, choices=range(1, 7))
    parser.add_argument("--series", choices=[*SERIES, "pilot"], required=True)
    parser.add_argument("--budget", action="store_true")
    args = parser.parse_args()
    if args.series == "pilot" and args.budget:
        parser.error("pilot has no budget treatment")
    folder = args.folder / (("budget-" if args.budget else "") + args.series)
    folder.mkdir(parents=True, exist_ok=False)
    lab.BIN = LAB / "target/release/examples/action_loop"
    sources = [
        Path(__file__).resolve(),
        HERE / "PLAN.md",
        HERE / "PILOT.md",
        HERE / "BUDGET.md",
        HOST,
        LAB / "aesm_paths/study.py",
        LAB / "temporal_access/study.py",
        LAB / "neural_scaling/runner.py",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    metadata = {
        "commits": {
            r: subprocess.check_output(
                ["git", "-C", CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "source": {str(f.relative_to(CORE.parent)): checksum(f) for f in sources},
        "version": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "binary": checksum(lab.BIN),
        "backend": "CPU",
        "python": platform.python_version(),
        "build": "cargo build --offline --locked --release --example action_loop",
        "workers": args.workers,
        "wall_limit_s": 90,
        "address_limit_mib": 2048,
        "series": args.series,
        "budget": args.budget,
    }
    pairs = list(product(*SERIES.get(args.series, ([84000], [8400]))))
    jobs = {f"{s}-{f}-loop": base(s, f) for s, f in pairs}

    if args.budget:
        jobs = {
            f"{s}-{f}-{side}": dict(base(s, f), budget=side, habituation=False)
            for s, f in pairs
            for side in ("Outgoing", "Incoming")
        }

    def execute(pool, batch):
        lab.save(folder / "manifest.json.gz", dict(metadata, jobs=jobs))
        costs = dict(pool.map(lambda spec: run(folder, spec), batch.items()))
        failed = {k: v for k, v in costs.items() if v.get("reason")}
        lab.save(folder / "failures.json", failed)
        print(args.series, len(costs), "runs", len(failed), "failures", flush=True)
        if failed:
            raise SystemExit(1)

    with ThreadPoolExecutor(args.workers) as pool:
        execute(pool, jobs)
        if args.series == "pilot" or args.budget:
            return
        controls = {}
        for seed, family in pairs:
            stem = f"{seed}-{family}-"
            tape = lab.load(folder / (stem + "loop.json.gz"))["result"]["movements"]
            controls.update(
                {stem + arm: j for arm, j in paired(jobs[stem + "loop"], family, tape).items()}
            )
        jobs.update(controls)
        execute(pool, controls)


if __name__ == "__main__":
    main()
