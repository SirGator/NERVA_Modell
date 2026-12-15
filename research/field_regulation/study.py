"""Archived RGB presentations. No pair identity, readout or outcome enters Rust."""

import argparse
import csv
import gzip
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

from fixed_vision import study as old
from fixed_vision.analysis import require
from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BIN = LAB / "target/release/examples/field_regulation"
ARCHIVE = LAB / "fixed_vision/results/load/sessions.csv.gz"
VIEWS = ("shift", "one", "two", "base", "zoom4", "stripe", "font")
STAGES = ("pre", "immediate", "rest", "late")
PARTNERS = {81: 82, 82: 81, 83: 84, 84: 83, 85: 86, 86: 85}


def rows(path):
    with gzip.open(path, "rt") as fp:
        yield from csv.DictReader(fp)


@cache
def images(family):
    packets = []
    for f, views in [(family, VIEWS), (PARTNERS[family], VIEWS[:2])]:
        archive = old.images(f, 1)
        packets.extend(archive[2 * old.VIEWS.index(v) + side] for v in views for side in range(2))
    for side in range(2):
        for i in (0, 2):
            before, after = (dict(packets[k + side]) for k in (i, i + 2))
            require(
                len(after) > len(before) and all(after.get(j) == x for j, x in before.items()),
                "changed cue",
            )
    return packets


def request(s):
    if s["series"] == "anchor":
        return old.request({**s, "divisor": 1})
    frames, tags = [], []
    lead = (s["seed"] + s["family"]) % 2
    pilot = s["series"] == "pilot"

    def emit(phase, v=None, k=None, probe=False, cut=None, other=False):
        idx = None if v is None else 2 * VIEWS.index(v) + k + 14 * int(other)
        frames.append({"probe": probe, "input": idx, "cut": cut, "omit": False})
        tags.append([phase, v, k])

    def panel(phase):
        emit(phase, probe=True)
        for v in ("shift", "two") if pilot else VIEWS:
            for side in (0, 1):
                emit(phase, v, side, True)
        if not pilot and phase in ("rest", "late") and s["layout"] == "feedback":
            for cut in (False, True):
                for v in ("shift", "two"):
                    for side in (0, 1):
                        emit(phase + ("_cut_c" if cut else "_cut_i"), v, side, True, cut)

    def experience(phase, cycles, other):
        for _ in range(cycles):
            for v in VIEWS[:2]:
                for k in (lead, 1 - lead):
                    side = lead if not other and s["arm"] == "repeat" else k
                    emit(phase, v, side, other=other)

    panel("pre")
    experience("experience", 6, False)
    panel("immediate")
    for _ in range(12):
        emit("pause")
    panel("rest")
    experience("interference", 3, True)
    for _ in range(12):
        emit("sleep")
    panel("late")
    return {
        "seed": s["seed"],
        "layout": s["layout"],
        "divisor": 1,
        "dose": s["dose"],
        "images": images(s["family"]),
        "frames": frames,
        "plastic": s["arm"] != "frozen",
        "field": s["field"],
    }, tags


def run(folder, s):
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
    lab.save(folder / (s["id"] + ".json.gz"), dict(**rec, cost=cost))
    return s["id"], cost


def get(folder, s):
    item = lab.load(folder / (s["id"] + ".json.gz"))
    job, tags = request(s)
    require(
        item["spec"] == s
        and not item["cost"].get("reason")
        and item["tags"] == tags
        and lab.digest(job) == item["request_sha"]
        and lab.digest(item["result"]) == item["output_sha"],
        s["id"],
    )
    return item, job, tags


def stage(folder, jobs, workers, extra):
    require(1 <= workers <= 6 and len({s["id"] for s in jobs}) == len(jobs), "job design")
    folder.mkdir(exist_ok=False, parents=True)
    files = [
        HERE / "study.py",
        HERE / "PILOT.md",
        HERE / "pilot.py",
        LAB / "examples/field_regulation.rs",
        LAB / "examples/fixed_vision/layout.rs",
        LAB / "fixed_vision/study.py",
        LAB / "fixed_vision/analysis.py",
        LAB / "neural_scaling/runner.py",
        LAB / "temporal_access/study.py",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        old.OLD,
        old.FRESH,
        ARCHIVE,
        old.CORE / "Cargo.toml",
        *(old.CORE / "src").rglob("*.rs"),
        *extra,
    ]
    manifest = {
        "jobs": jobs,
        "binary": checksum(BIN),
        "workers": workers,
        "backend": "CPU",
        "build": "cargo build --offline --locked --release --example field_regulation",
        "python": platform.python_version(),
        "machine": platform.machine(),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "commits": {
            repo: subprocess.check_output(
                ["git", "-C", old.CORE.parent / repo, "rev-parse", "HEAD"], text=True
            ).strip()
            for repo in lab.REPOS
        },
        "source": {str(f.relative_to(old.CORE.parent)): checksum(f) for f in files},
        "address_limit_mib": 2048,
        "wall_limit_s": 90,
    }
    lab.save(folder / "manifest.json.gz", manifest)
    lab.BIN = BIN
    with ThreadPoolExecutor(workers) as pool:
        costs = {}
        for i, (label, cost) in enumerate(pool.map(lambda s: run(folder, s), jobs), 1):
            costs[label] = cost
            if i % 100 == 0 or cost.get("reason"):
                print(i, len(jobs), label, cost, flush=True)
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(len(costs), "runs", len(failed), "failures", flush=True)
    require(
        not failed and len(costs) == len(jobs) and checksum(BIN) == manifest["binary"],
        "failed session or changed binary",
    )


def parser():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--workers", type=int, choices=range(1, 7), default=6)
    return p.parse_args()
