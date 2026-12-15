"""Cross the two perturbations without changing either simulator or passing any labels."""

import argparse
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from link_learning.analysis import check
from link_learning.schedule import request
from neural_scaling import runner as lab
from temporal_access.study import checksum
from timing_links import study as time

HERE = Path(__file__).resolve().parent


def design():
    for series, ds in [("A", 40), ("B", 50)]:
        for i, j, o, t, lag in product(
            range(1, 5), range(1, 4), (0, 4), ("base", "compound"), (1700, 2000)
        ):
            seeds = 83000 + ds + i, 8300 + ds + j
            arms = (
                ("learn", "frozen", "scramble", "break1")
                if (o, t, lag) == (4, "compound", 1700)
                else ("learn",)
            )
            for arm in arms:
                yield {
                    "id": f"{series}-{i}-{j}-{o}-{t}-{lag}-{arm}",
                    "series": series,
                    "seed": seeds[0],
                    "family": seeds[1],
                    "overlap": o,
                    "condition": t,
                    "lag": lag,
                    "arm": arm,
                }


def protocol(s, src):
    task, tags = time.protocol(s)
    shared, labels = request(s["seed"], s["family"], s["arm"], s["overlap"])
    check(labels == tags, "different clock descriptors")
    task["src"] = src
    for target, spatial, tag in zip(task["job"]["frames"], shared["frames"], tags, strict=True):
        pulses = target["pulses"]
        stimulus = spatial["pulses"]
        # Pulse indices have not been sorted by time. All background events are appended.
        expected = 2 if s["condition"] == "compound" and (stimulus or tag) else 0
        check(len(pulses) == len(stimulus) + expected, "background count")
        for i, (base, cell) in enumerate(stimulus):
            at = pulses[i][0]
            check(abs(at - base) <= 150, "jitter")
            pulses[i] = (at + (s["lag"] - 2000 if base == 3000 else 0), cell)
        if target["cut"]:
            target["cut"] = spatial["cut"][: 16 - s["overlap"]]
    return task, tags


def run(folder, s, src):
    job, _ = protocol(s, src)
    data = {"spec": s, "request": lab.digest(job)}
    try:
        out, cost = lab.execute(job)
        if not cost.get("reason"):
            data.update(result=out, output=lab.digest(out))
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(folder / (s["id"] + ".json.gz"), dict(**data, cost=cost))
    return s["id"], cost


def stage(folder, workers):
    folder.mkdir(parents=True)
    jobs = list(design())
    files = [
        HERE / "PLAN.md",
        HERE / "study.py",
        time.HERE / "study.py",
        time.LAB / "examples/timing_links.rs",
        time.LAB / "examples/link_learning.rs",
        time.LAB / "link_learning/schedule.py",
        time.LAB / "link_learning/study.py",
        time.LAB / "neural_scaling/runner.py",
        time.LAB / "temporal_access/study.py",
        time.LAB / "Cargo.toml",
        time.LAB / "Cargo.lock",
        time.CORE / "Cargo.toml",
        *(time.CORE / "src").rglob("*.rs"),
    ]
    manifest = {
        "jobs": jobs,
        "commits": {
            r: subprocess.check_output(
                ["git", "-C", time.CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "binary": checksum(time.ENGINE),
        "generator": checksum(time.BIN),
        "source": {str(x.relative_to(time.CORE.parent)): checksum(x) for x in files},
        "backend": "CPU",
        "workers": workers,
        "python": platform.python_version(),
        "machine": platform.machine(),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "build": "cargo build --offline --locked --release --example timing_links --example link_learning",
        "address_limit_mib": 2048,
        "wall_limit_s": 90,
    }
    lab.save(folder / "manifest.json.gz", manifest)
    src = time.sources({s["seed"] for s in jobs})
    lab.BIN = time.ENGINE
    with ThreadPoolExecutor(workers) as pool:
        costs = dict(pool.map(lambda s: run(folder, s, src[s["seed"]]), jobs))
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(len(costs), "runs", len(failed), "failures", flush=True)
    check(
        not failed
        and len(costs) == len(jobs) == 264
        and checksum(time.ENGINE) == manifest["binary"]
        and checksum(time.BIN) == manifest["generator"],
        "invalid series",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=5)
    opts = p.parse_args()
    stage(opts.folder, opts.workers)
