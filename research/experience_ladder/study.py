"""Generate physical stimuli and run the unchanged LR-0079 Rust host."""

import argparse
import platform
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from neural_scaling import runner as lab
from separation.study import BIN, CORE, LAB, setup
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
SERIES = {
    "pilot": ([80000], [8100]),
    "one": (range(80001, 80009), range(8101, 8105)),
    "two": (range(80011, 80019), range(8111, 8115)),
}
RULES = ("standard", "protect", "practice")
ARMS = tuple(r + suffix for r in RULES for suffix in ("", "_b", "_c", "_d")) + (
    "frozen",
    "again",
    "random",
)


def design(group):
    for seed, family, arm in product(*SERIES[group], ARMS):
        yield {
            "id": f"{group}-{seed}-{family}-{arm}",
            "seed": seed,
            "family": family,
            "arm": arm,
            "group": group,
        }


def patterns(seed):
    # Three independent bits counterbalance axis, orientation 1 and orientation 2.
    halves = frozenset(range(32))
    even = frozenset(range(0, 64, 2))
    universe = frozenset(range(64))
    pairs = [halves, even] if seed % 2 else [even, halves]
    result = []
    for i, first in enumerate(pairs):
        second = universe - first
        result.extend((first, second) if (seed >> (1 + i)) & 1 else (second, first))
    return result


def request(s):
    rule, _, swap = s["arm"].partition("_")
    arm = {"protect": "guard16", "frozen": "frozen"}.get(rule, "fixed")
    config = setup(dict(s, n=256, arm=arm))
    order = patterns(s["seed"])
    rng = random.Random(800000 + s["family"])
    frames, tags = [], []

    def add(first=None, item=None, omit=False):
        probe = item is not None
        pulses = (
            []
            if first is None
            else [
                (port, 1000 if port in first else 3000)
                for port in range(64)
                if not omit or port % 16 not in (0, 3)
            ]
        )
        pulses.sort(key=lambda p: p[1])
        frames.append(
            {"probe": probe, "gate": False, "drive": bool(pulses) and not probe, "pulses": pulses}
        )
        tags.append((step, item, omit))

    def probe():
        for i, first in enumerate(order):
            add(first, i)
            add(first, i, True)

    step = 0
    probe()
    for block in range(4):
        step += 1
        target = 0 if rule == "again" or swap == "abcd"[block] else block
        for n in range(16):
            if rule == "random":
                add(set(rng.sample(range(64), 32)))
            elif rule == "practice" and block and n % 4 == 3:
                add(order[(n // 4) % block])
            else:
                add(order[target])
        add()
        add()
        probe()
    step += 1
    for _ in range(8):
        add()
    probe()
    return {"setup": config, "frames": frames}, tags


def run(folder, s):
    job, _ = request(s)
    record = {"spec": s, "request_sha": lab.digest(job)}
    try:
        out, cost = lab.execute(job)
        record.update(result=out, output_sha=lab.digest(out))
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(folder / (s["id"] + ".json.gz"), dict(**record, cost=cost))
    return s["id"], cost


def stage(folder, group, workers):
    folder.mkdir(parents=True)
    jobs = list(design(group))
    lab.BIN = BIN
    files = [
        HERE / "PLAN.md",
        *HERE.glob("*.py"),
        LAB / "examples/separation.rs",
        LAB / "examples/aesm/graph.rs",
        LAB / "separation/study.py",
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
            repo: subprocess.check_output(
                ["git", "-C", CORE.parent / repo, "rev-parse", "HEAD"], text=True
            ).strip()
            for repo in lab.REPOS
        },
        "binary": checksum(BIN),
        "source": {str(p.relative_to(CORE.parent)): checksum(p) for p in files},
        "backend": "CPU",
        "workers": workers,
        "python": platform.python_version(),
        "machine": platform.machine(),
        "rustc": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "build": "cargo build --offline --locked --release --example separation",
        "address_limit_mib": 2048,
        "wall_limit_s": 90,
    }
    lab.save(folder / "manifest.json.gz", manifest)
    with ThreadPoolExecutor(workers) as pool:
        costs = dict(pool.map(lambda s: run(folder, s), jobs))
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
