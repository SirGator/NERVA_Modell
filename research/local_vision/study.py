"""Generate physical frames and trial arms outside of NERVA."""

import argparse
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from itertools import product
from pathlib import Path

from fixed_vision import study as old
from fixed_vision.analysis import require
from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BINARY = LAB / "target/release/examples/local_vision"
MODES = ("plain", "depress", "inhibit")
ARMS = ("varied", "frozen", "repeat", "solo")
VIEWS = ("shift", "one", "two", "stripe", "base", "font")
STAGES = ("pre", "immediate", "rest", "late")


def design(split=False):
    if split:
        for period, s, f, mode, arm in product(
            ("single", "double"), range(80021, 80027), range(81, 87), MODES[:2], ARMS
        ):
            yield {
                "id": f"{period}-{s}-{f}-{mode}-{arm}",
                "series": period,
                "seed": s,
                "family": f,
                "mode": mode,
                "arm": arm,
            }
        return
    for series, start in (("one", 80001), ("two", 80011)):
        for s, f, mode, arm in product(range(start, start + 6), range(81, 87), MODES, ARMS):
            yield {
                "id": f"{s}-{f}-{mode}-{arm}",
                "series": series,
                "seed": s,
                "family": f,
                "mode": mode,
                "arm": arm,
            }


@lru_cache(maxsize=6)
def images(family):
    packets = []
    for f, views in ((family, VIEWS), (81 + (family - 80) % 6, ("shift", "one"))):
        rows = old.images(f, 1)
        packets.extend(rows[2 * old.VIEWS.index(v) + k] for v in views for k in (0, 1))
    # Neighbors do not occlude or replace the target in the physical capture.
    for side in range(2):
        for i in (0, 2):
            prior, later = (dict(packets[side + j]) for j in (i, i + 2))
            require(
                len(later) > len(prior) and all(later.get(k) == v for k, v in prior.items()),
                "changed target",
            )
    return packets


def request(spec):
    lead = (spec["seed"] + spec["family"]) % 2
    frames, tags = [], []

    def panel(phase):
        for i, v in enumerate(VIEWS):
            for k in (0, 1):
                frames.append([True, 2 * i + k])
                tags.append([phase, v, k])

    def experience(phase, cycles, other):
        for _ in range(cycles):
            for v in (0, 1):
                for k in (lead, 1 - lead):
                    side = lead if not other and spec["arm"] == "repeat" else k
                    variant = 0 if not other and spec["arm"] == "solo" else v
                    frames.append([False, (12 if other else 0) + 2 * variant + side])
                    tags.append([phase, VIEWS[variant], side])

    def quiet(name):
        for _ in range(12):
            frames.append([False, None])
            tags.append([name, "none", None])

    panel("pre")
    experience("experience", 6, False)
    panel("immediate")
    quiet("pause")
    panel("rest")
    experience("interference", 3, True)
    quiet("sleep")
    panel("late")
    return {
        **({"split": True} if spec["series"] == "double" else {}),
        "seed": spec["seed"],
        "dynamics": spec["mode"],
        "plastic": spec["arm"] != "frozen",
        "images": images(spec["family"]),
        "frames": frames,
    }, tags


def manifest(workers, split):
    core = old.CORE
    files = [
        *HERE.glob("*.py"),
        HERE / "PLAN.md",
        HERE / "PULSES.md",
        LAB / "examples/local_vision.rs",
        LAB / "examples/fixed_vision/layout.rs",
        old.OLD,
        old.FRESH,
        LAB / "fixed_vision/study.py",
        LAB / "fixed_vision/analysis.py",
        LAB / "neural_scaling/runner.py",
        LAB / "neural_scaling/fit_models.py",
        LAB / "selectivity/tables.py",
        LAB / "temporal_access/study.py",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        core / "Cargo.toml",
        *(core / "src").rglob("*.rs"),
    ]
    return {
        "binary": checksum(BINARY),
        "workers": workers,
        "jobs": list(design(split)),
        "commands": "cargo build --offline --locked --release --example local_vision",
        "commits": {
            r: subprocess.check_output(
                ["git", "-C", core.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "sources": {str(f.relative_to(core.parent)): checksum(f) for f in files},
        "python": platform.python_version(),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "cpu": platform.machine(),
        "backend": "CPU",
        "limit_mib": 2048,
        "timeout_s": 90,
    }


def run(folder, workers, split):
    folder.mkdir(exist_ok=False, parents=True)
    lab.BIN = BINARY
    lab.save(folder / "manifest.json.gz", manifest(workers, split))

    def trial(s):
        try:
            job, tags = request(s)
            output, cost = lab.execute(job)
            item = {
                "spec": s,
                "tags": tags,
                "request_sha": lab.digest(job),
                "output_sha": lab.digest(output),
                "result": output,
                "cost": cost,
            }
        except (ValueError, TypeError, KeyError, IndexError, OSError, RuntimeError) as error:
            cost = {"reason": "host", "error": repr(error)}
            item = {"spec": s, "cost": cost}
        lab.save(folder / (s["id"] + ".json.gz"), item)
        return s["id"], cost

    with ThreadPoolExecutor(workers) as pool:
        complete = list(pool.map(trial, design(split)))
    failed = {k: v for k, v in complete if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(len(complete), "sessions", len(failed), "failures")
    require(not failed, "invalid sessions")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=5)
    p.add_argument("--split", action="store_true")
    opts = p.parse_args()
    run(opts.folder, opts.workers, opts.split)
