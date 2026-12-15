"""Fresh starts for the two follow-up contrasts, with an unchanged host."""

import argparse
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from neural_scaling import runner as lab
from temporal_access.study import checksum

from .study import ADAPT, BIN, CORE, ENGINE, HERE, run, sources


def design():
    arms = [("base", "learn"), ("lag1700", "learn")] + [("dynamic", arm) for arm in ADAPT]
    for group, offset in (("confirm1", 20), ("confirm2", 30)):
        for ds, df, (condition, arm) in product(range(1, 4), range(1, 3), arms):
            seed, family = 83000 + offset + ds, 8300 + offset + df
            yield {
                "id": f"{group}-{seed}-{family}-{condition}-{arm}",
                "group": group,
                "seed": seed,
                "family": family,
                "condition": condition,
                "arm": arm,
            }


def stage(folder, workers):
    folder.mkdir(parents=True)
    jobs = list(design())
    main = lab.load(HERE / "results" / "manifest.json.gz")
    paths = [CORE.parent / k for k in main["source"]] + [HERE / "phase.py", HERE / "PHASE.md"]
    manifest = dict(
        main,
        jobs=jobs,
        workers=workers,
        binary=checksum(ENGINE),
        original_binary=checksum(BIN),
        python=platform.python_version(),
        machine=platform.machine(),
        rustc=subprocess.check_output(["rustc", "-V"], text=True).strip(),
        commits={
            repo: subprocess.check_output(
                ["git", "-C", CORE.parent / repo, "rev-parse", "HEAD"], text=True
            ).strip()
            for repo in lab.REPOS
        },
        source={str(f.relative_to(CORE.parent)): checksum(f) for f in paths},
    )
    lab.save(folder / "manifest.json.gz", manifest)
    src = sources({s["seed"] for s in jobs})
    lab.BIN = ENGINE
    with ThreadPoolExecutor(workers) as pool:
        costs = dict(pool.map(lambda s: run(folder, s, src[s["seed"]]), jobs))
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(len(costs), "runs", len(failed), "failures", flush=True)
    if (
        failed
        or len(costs) != len(jobs)
        or checksum(ENGINE) != manifest["binary"]
        or checksum(BIN) != manifest["original_binary"]
    ):
        raise RuntimeError("see failures and binary checksums")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, choices=range(1, 7), default=6)
    args = p.parse_args()
    stage(args.folder, args.workers)
