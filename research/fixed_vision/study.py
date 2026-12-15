"""Generate physical currents and exposure schedule. Only Rust advances state."""

import argparse
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from itertools import product
from pathlib import Path

from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
CORE = LAB.parents[1] / "NERVA"
OLD = LAB / "selective_vm/results/bank.json.gz"
FRESH = HERE / "results/debian.json.gz"
BINARY = LAB / "target/release/examples/fixed_vision"
LAYOUTS = ("flat", "chain", "relay", "feedback")
ARMS = ("both", "frozen", "repeat")
VIEWS = ("base", "shift", "one", "two", "zoom4", "font", "stripe", "omit")


def design(load=False):
    if load:
        for s, f, u, layout, arm in product(
            range(79011, 79017), range(81, 87), (1, 2, 3), LAYOUTS, ARMS
        ):
            yield {
                "id": f"{s}-{f}-x{u}-{layout}-{arm}",
                "seed": s,
                "family": f,
                "divisor": 1,
                "dose": u,
                "layout": layout,
                "arm": arm,
            }
        return
    for s, f, d, layout, arm in product(range(79001, 79007), range(81, 87), (1, 2), LAYOUTS, ARMS):
        yield {
            "id": f"{s}-{f}-{d}-{layout}-{arm}",
            "seed": s,
            "family": f,
            "divisor": d,
            "layout": layout,
            "arm": arm,
        }


def raster(image, d):
    if d == 1:
        return image
    sums = {}
    for j, channel in image:
        address = (j // 1280 // d) * (1280 // d) + (j % 1280 // d)
        acc = sums.setdefault(address, [0, 0, 0])
        for k, x in enumerate(channel):
            acc[k] += x
    means = [[i, [round(v / (d * d)) for v in group]] for i, group in sorted(sums.items())]
    return [entry for entry in means if any(entry[1])]


@lru_cache(maxsize=12)
def images(family, d):
    first = lab.load(OLD)[str(family)]
    views = lab.load(FRESH)[str(family)]
    views["base"] = [first[i]["changes"] for i in (0, 3)]
    views["stripe"] = [[[i, c] for i, c in image if i % 4 != 0] for image in views["shift"]]
    return [raster(image, d) for v in VIEWS[:-1] for image in views[v]]


def request(spec):
    tags, frames = [], []
    lead = (spec["seed"] + spec["family"]) % 2

    def send(phase, view, side, probe, cut=None):
        k = None if side is None else 2 * VIEWS.index("base" if view == "omit" else view) + side
        frames.append({"probe": probe, "cut": cut, "input": k, "omit": view == "omit"})
        tags.append([phase, view, side])

    def panel(phase, cut=None):
        for v in VIEWS:
            for k in (0, 1):
                send(phase, v, k, True, cut)

    panel("pre")
    for i in range(8):
        send("first", "base", lead, False)
    for k in (0, 1):
        send("novelty", "base", k, True)
    for i in range(8):
        send("second", "base", lead if spec["arm"] == "repeat" else 1 - lead, False)
    for i in range(2):
        send("rest", "blank", None, False)
    panel("post")
    if spec["layout"] == "feedback":
        panel("cut_i", False)
        panel("cut_c", True)
    job = {
        "seed": spec["seed"],
        "layout": spec["layout"],
        "divisor": spec["divisor"],
        "plastic": spec["arm"] != "frozen",
        "images": images(spec["family"], spec["divisor"]),
        "frames": frames,
    }
    if "dose" in spec:
        job["dose"] = spec["dose"]
    return job, tags


def manifest(jobs, workers):
    def command(*args):
        return subprocess.check_output(args, text=True).strip()

    files = [
        HERE / "PLAN.md",
        HERE / "LOAD.md",
        *HERE.glob("*.py"),
        LAB / "examples/fixed_vision.rs",
        LAB / "examples/fixed_vision/layout.rs",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        LAB / "neural_scaling/runner.py",
        LAB / "neural_scaling/fit_models.py",
        LAB / "selectivity/tables.py",
        LAB / "temporal_access/study.py",
        OLD,
        FRESH,
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    return {
        "commits": {
            r: command("git", "-C", CORE.parent / r, "rev-parse", "HEAD") for r in lab.REPOS
        },
        "sources": {str(p.relative_to(CORE.parent)): checksum(p) for p in files},
        "binary": checksum(BINARY),
        "workers": workers,
        "jobs": jobs,
        "cpu": platform.machine(),
        "rustc": command("rustc", "-V"),
        "python": platform.python_version(),
        "backend": "CPU",
        "build": "cargo build --offline --locked --release --example fixed_vision",
        "address_mib": 2048,
        "timeout_s": 90,
    }


def run(root, workers, load):
    root.mkdir(exist_ok=False, parents=True)
    jobs = list(design(load))
    lab.BIN = BINARY
    lab.save(root / "manifest.json.gz", manifest(jobs, workers))

    def submit(spec):
        try:
            job, tags = request(spec)
            result, cost = lab.execute(job)
            item = {
                "spec": spec,
                "tags": tags,
                "result": result,
                "request_sha": lab.digest(job),
                "output_sha": lab.digest(result),
                "cost": cost,
            }
        except (ValueError, KeyError, TypeError, IndexError, RuntimeError, OSError) as exc:
            cost = {"reason": "host", "error": repr(exc)}
            item = {"spec": spec, "cost": cost}
        lab.save(root / (spec["id"] + ".json.gz"), item)
        return spec["id"], cost

    with ThreadPoolExecutor(workers) as pool:
        failed = {k: v for k, v in pool.map(submit, jobs) if v.get("reason")}
    lab.save(root / "failures.json", failed)
    print(len(jobs), "sessions", len(failed), "failures", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=5)
    p.add_argument("--load", action="store_true")
    opts = p.parse_args()
    run(opts.folder, opts.workers, opts.load)
