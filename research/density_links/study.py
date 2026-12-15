"""Prespecified degree, mass, budget and initial strength families."""

import argparse
import multiprocessing
import platform
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from link_learning.schedule import assignments
from link_learning.schedule import request as reference
from neural_scaling import runner as lab
from temporal_access.study import checksum

from . import extended

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
CORE = LAB.parents[1] / "NERVA"
BIN = LAB / "target/release/examples/density_links"
SIZES = (128, 192, 256, 320, 384, 512)
DEGREES = (4, 8, 16, 32, 64, 128)
SERIES = {
    "reference": ([80501, 80511], [8501, 8511]),
    "pilot": ([81000], [8150]),
    "screen": (range(81001, 81005), range(8151, 8153)),
    "one": (range(81101, 81109), range(8161, 8165)),
    "two": (range(81111, 81119), range(8171, 8175)),
}


def group_sites(n, width, family):
    order = Random(family).sample(range(n), n)
    return [
        [order[i : i + width] for i in range(base, base + 4 * width, width)]
        for base in range(0, width * 16, 4 * width)
    ]


def configs(group):
    variants = defaultdict(list)

    def add(n, m, kind, norm=False, width=None, arm="learn"):
        if not 4 * n <= m <= n * (n - 1):
            raise ValueError("unrealizable")
        variants[n, m, bool(norm and m != 32 * n), width or n // 16, arm].append(kind)

    if group == "reference":
        for arm in ("learn", "frozen", "scramble"):
            add(256, 16384, "reference", arm=arm)
    elif group == "screen":
        for n in SIZES:
            for k in DEGREES:
                if n <= k:
                    continue
                add(n, n * k, "grid")
                add(n, n * k, "matched", True)
            quarter = n * (n - 1) // 4
            add(n, quarter, "quarter")
            add(n, 8192, "budget")
            add(n, 64 * n, "fixed64", width=8)
            add(n, quarter, "fixed25", width=8)
        for norm in (False, True):
            add(128, 128 * 127, "complete", norm)
    elif group == "pilot":
        for n, k, norm in [
            (128, 127, False),
            (512, 128, False),
            (256, 4, True),
            (512, 4, True),
            (320, 128, True),
        ]:
            add(n, n * k, "pilot", norm)
    else:
        for k, norm, arm in product((8, 64), (False, True), ("learn", "frozen", "scramble")):
            add(256, 256 * k, "confirm", norm, arm=arm)
        for k in (32, 128):
            add(256, 256 * k, "confirm")
    for (n, m, norm, w, arm), roles in variants.items():
        yield {"n": n, "m": m, "norm": int(norm), "width": w, "arm": arm, "roles": "+".join(roles)}


def design(group):
    seeds, sources = SERIES[group]
    starts = list(zip(seeds, sources, strict=True) if group == "reference" else product(seeds, sources))
    for cfg, (seed, family) in product(configs(group), starts):
        name = "-".join(str(cfg[k]) for k in ("n", "m", "norm", "width", "arm"))
        yield dict(id=f"{group}-{seed}-{family}-{name}", group=group, seed=seed, family=family, **cfg)


def request(s):
    # Reuse the exact LR-0080 stimulus order, labels remain outside the simulator.
    n, w = s["n"], s["width"]
    job, tags = reference(s["seed"], s["family"], s["arm"])
    old, maps, _ = assignments(s["family"])
    sites = group_sites(n, w, s["family"])
    lookup = {g[0]: sites[b][j] for b, layer in enumerate(old) for j, g in enumerate(layer)}
    for t, f in zip(tags, job["frames"], strict=True):
        if t:
            _, b, i, view = t
            if view != "empty":
                f["pulses"] = [(1000, j) for j in sites[b][i][w // 4 if view == "omit" else 0 :]]
            if f["cut"]:
                f["cut"] = lookup[f["cut"][0]]
        elif f["pulses"]:
            f["pulses"] = [(time, j) for time, first in f["pulses"][::16] for j in lookup[first]]
    job.update(n=n, contacts=s["m"], normalized=bool(s["norm"]))
    return job, tags, sites, maps


def run(folder, s):
    job, *_ = request(s)
    record = {"spec": s, "request_sha": lab.digest(job)}
    try:
        out, cost = extended.execute(BIN, job) if s["m"] >= 127 * s["n"] else lab.execute(job)
        record.update(result=out, output_sha=lab.digest(out))
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(folder / (s["id"] + ".json.gz"), dict(**record, cost=cost))
    return s["id"], cost


def stage(folder, group, workers, *, completed=None):
    folder.mkdir(parents=True)
    jobs = [s for s in design(group) if completed is None or s["id"] not in completed]
    lab.BIN = BIN
    files = [
        *HERE.glob("*.md"),
        *HERE.glob("*.py"),
        LAB / "examples/density_links.rs",
        *[LAB / "link_learning" / f for f in ("schedule.py", "analysis.py", "study.py", "effects.py")],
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
            r: subprocess.check_output(
                ["git", "-C", CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "binary": checksum(BIN),
        "source": {str(x.relative_to(CORE.parent)): checksum(x) for x in files},
        "backend": "CPU",
        "workers": workers,
        "machine": platform.machine(),
        "python": platform.python_version(),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "build": "cargo build --offline --locked --release --example density_links",
        "wall_limit_s": 90,
        "wall_limit_mean_degree_ge_127_s": extended.TIMEOUT,
        "address_limit_mib": 2048,
    }
    lab.save(folder / "manifest.json.gz", manifest)
    dense = sorted([s for s in jobs if s["m"] >= 127 * s["n"]], key=lambda s: -s["m"])
    ordinary = [s for s in jobs if s["m"] < 127 * s["n"]]
    costs = {}
    if dense:
        with multiprocessing.get_context("spawn").Pool(
            min(workers, len(dense)), maxtasksperchild=1
        ) as pool:
            costs.update(pool.starmap(run, [(folder, s) for s in dense], chunksize=1))
    with ThreadPoolExecutor(workers) as pool:
        costs.update(pool.map(lambda s: run(folder, s), ordinary))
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
