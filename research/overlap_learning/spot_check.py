"""Replay every refined validation, plus four levels from calibration and screening."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from neural_scaling import runner as lab

from .effects import load
from .refine import series_jobs
from .schedule import design
from .study import BIN, HERE, check, run


def replay(folder, workers):
    results = HERE / "results"
    lab.BIN = BIN
    for series in ("calibration", "screen", "one", "two"):
        dest = folder / series
        dest.mkdir(parents=True)
        if series in ("one", "two"):
            source = results / "fine"
            jobs = list(series_jobs(series, lab.load(source / "matched.json")))
        else:
            source = results
            jobs = list(design(series, lab.load(results / "matched.json")))
            jobs = [
                s
                for s in jobs
                if (s["seed"], s["family"]) == (jobs[0]["seed"], jobs[0]["family"])
                and s["k"] in (0, 4, 8, 16)
            ]
        reference = {r["id"]: r for r in load(source / series, "runs")}
        with ThreadPoolExecutor(workers) as pool:
            costs = dict(pool.map(lambda s, target=dest: run(target, s), jobs))
        check(len(costs) == len(jobs) > 0, "sample")
        for s in jobs:
            key = s["id"]
            old = reference[key]
            new = lab.load(dest / (key + ".json.gz"))
            check(
                not costs[key].get("reason")
                and new["request_sha"] == old["request"]
                and lab.digest(new["result"]) == old["output"] == new["output_sha"],
                key,
            )
        print(series, len(jobs), "input and output hashes identical", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=5)
    opts = p.parse_args()
    replay(opts.folder, opts.workers)
