"""Frozen STDP and isolated threshold recovery at four fixed horizons."""

import argparse
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from fixed_vision.analysis import require
from fixed_vision.study import CORE
from neural_scaling import runner as lab
from temporal_access.study import checksum

from .study import BIN, HERE, images

STEPS = (0, 12, 80, 160)
MODES = ("nested", "lower", "field", "static", "combined", "static_slow")


def design():
    for series, start, views in (("one", 84041, (83, 84)), ("two", 84051, (85, 86))):
        for seed, family, model, lead in product(range(start, start + 6), views, MODES, (0, 1)):
            field = {
                "nested": True,
                "gain": 0.1 if model in ("field", "combined") else 0.0,
                "lower": 0.16 if model != "nested" else 0.0,
                "offset": 0.25 if model in ("static", "static_slow") else 0.0,
                "slow": model in ("combined", "static_slow"),
            }
            yield {
                "id": f"{seed}-{family}-{model}-{lead}",
                "seed": seed,
                "family": family,
                "series": series,
                "model": model,
                "lead": lead,
                "field": field,
                "layout": "feedback",
                "arm": "frozen",
            }


def request(s):
    frames, tags = [], []

    def frame(index, tag=None):
        frames.append({"probe": tag is not None, "cut": None, "omit": False, "input": index})
        tags.append(tag)

    def panel(n):
        frame(None, [n, "empty", 0])
        for offset, label in ((0, "shift"), (4, "two")):
            for k in range(2):
                frame(offset + k, [n, label, k])

    panel(-1)
    for k in (s["lead"], 1 - s["lead"]):
        for _ in range(6):
            frame(k)
            frame(2 + k)
    last = 0
    for n in STEPS:
        for _ in range(n - last):
            frame(None)
        panel(n)
        last = n
    return {
        "seed": s["seed"],
        "layout": s["layout"],
        "divisor": 1,
        "dose": 2,
        "images": images(s["family"]),
        "plastic": False,
        "frames": frames,
        "field": s["field"],
    }, tags


def run(root, s):
    rec = {"spec": s}
    try:
        job, tags = request(s)
        out, cost = lab.execute(job)
        if not cost.get("reason"):
            rec.update(
                tags=tags, request_sha=lab.digest(job), output_sha=lab.digest(out), result=out
            )
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(root / (s["id"] + ".json.gz"), dict(**rec, cost=cost))
    return s["id"], cost


def stage(root, workers):
    root.mkdir(exist_ok=False, parents=True)
    jobs = list(design())
    # Same native executable as the main study, but a separate exposure schedule.
    main = lab.load(HERE / "results" / "manifest.json.gz")
    sources = [CORE.parent / k for k in main["source"]] + [
        HERE / "RECOVERY.md",
        HERE / "recovery.py",
    ]
    manifest = dict(
        main,
        jobs=jobs,
        binary=checksum(BIN),
        workers=workers,
        python=platform.python_version(),
        machine=platform.machine(),
        rustc=subprocess.check_output(["rustc", "-V"], text=True).strip(),
        commits={
            repo: subprocess.check_output(
                ["git", "-C", CORE.parent / repo, "rev-parse", "HEAD"], text=True
            ).strip()
            for repo in lab.REPOS
        },
        source={str(f.relative_to(CORE.parent)): checksum(f) for f in sources},
    )
    lab.save(root / "manifest.json.gz", manifest)
    lab.BIN = BIN
    with ThreadPoolExecutor(workers) as pool:
        costs = dict(pool.map(lambda s: run(root, s), jobs))
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(root / "failures.json", failed)
    require(
        not failed and len(costs) == len(jobs) and checksum(BIN) == manifest["binary"],
        "failure or changed binary",
    )
    print(len(costs), "runs", len(failed), "failures", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, choices=range(1, 7), default=6)
    args = p.parse_args()
    stage(args.folder, args.workers)
