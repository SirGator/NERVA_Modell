"""Physical-only clock perturbations around the native LR-0080 experiment."""

import argparse
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from link_learning.schedule import request
from link_learning.study import BIN, CORE, LAB, SERIES
from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
ENGINE = BIN.with_name("timing_links")
CONTROLS = ("learn", "frozen", "scramble", "break1", "swap1")
ISOLATED = (
    "spread100",
    "spread300",
    "lag1200",
    "lag1700",
    "lag2800",
    "lag4000",
    "jitter_train",
    "jitter_test",
    "jitter_both",
    "duration",
    "half",
    "background",
)
ADAPT = ("ledger", "adaptive", "delay_only", "permuted")


def design():
    for group in ("one", "two"):
        for seed, family in product(*SERIES[group]):
            yield {
                "id": f"{group}-{seed}-{family}-learn",
                "group": group,
                "seed": seed,
                "family": family,
                "condition": "anchor",
                "arm": "learn",
            }
    for group, offset in (("fresh1", 0), ("fresh2", 10)):
        for ds, df in product(range(1, 5), range(1, 4)):
            seed, family = 83000 + offset + ds, 8300 + offset + df
            specs = list(product(("base", "compound"), CONTROLS)) + [
                (name, "learn") for name in ISOLATED
            ]
            if ds <= 3 and df <= 2:
                specs.extend(("dynamic", name) for name in ADAPT)
            for cond, arm in specs:
                yield {
                    "id": f"{group}-{seed}-{family}-{cond}-{arm}",
                    "group": group,
                    "seed": seed,
                    "family": family,
                    "condition": cond,
                    "arm": arm,
                }


def protocol(spec):
    family, cond, arm = spec["family"], spec["condition"], spec["arm"]
    policy = "fixed"
    if cond == "dynamic":
        policy = "ledger" if arm == "ledger" else "adaptive"
        arm = {"permuted": "scramble", "delay_only": "frozen"}.get(arm, "learn")
    job, tags = request(spec["seed"], family, arm)
    spread = (
        100 if cond in ("spread100", "compound") else 300 if cond in ("spread300", "dynamic") else 0
    )
    background = {"background": 4, "compound": 2}.get(cond, 0)
    lag = int(cond[3:]) if cond.startswith("lag") else 2000
    seen = 0
    for frame, tag in zip(job["frames"], tags, strict=True):
        # Train and test have disjoint namespaces. Probes of the same physical
        # cue share all draws, including the reduced and cut counterfactuals.
        if tag is None:
            k = seen
            seen += 1
            if cond == "half" and k % 66 >= 32:
                frame["pulses"] = []
            if not frame["pulses"]:
                continue
            key = f"T{k}"
        else:
            step, start, cue, view = tag
            key = f"P{step}-{start}-{cue}" if view != "empty" else f"E{step}"
        jitter = (
            150
            if cond == "compound"
            else 200
            if cond in ("jitter_both", "jitter_test" if tag else "jitter_train")
            else 0
        )
        if not (jitter or background or lag != 2000 or cond == "duration"):
            continue
        rng = Random(f"8300-{family}-{key}")
        delta = [rng.randint(-jitter, jitter) for _ in range(32)] if jitter else [0] * 32
        offset = 4 if tag and tag[-1] == "omit" else 0
        pulses = []
        for i, (t, j) in enumerate(frame["pulses"], start=offset):
            us = 1000 + (lag if t == 3000 else 0) + delta[i]
            if cond == "duration":
                us += (-450, -150, 150, 450)[i % 4]
            pulses.append((us, j))
        pulses.extend((rng.randint(750, 6500), rng.randrange(256)) for _ in range(background))
        frame["pulses"] = pulses
    return {"job": job, "spread": spread, "policy": policy}, tags


def sources(seeds):
    lab.BIN = BIN
    return {
        s: lab.execute({"seed": s, "plastic": True, "frames": []})[0]["src"] for s in sorted(seeds)
    }


def run(folder, s, src):
    task, _ = protocol(s)
    task["src"] = src
    record = {"spec": s, "input_sha": lab.digest(task)}
    try:
        out, cost = lab.execute(task)
        if not cost.get("reason"):
            record.update(result=out, output_sha=lab.digest(out))
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(folder / (s["id"] + ".json.gz"), dict(**record, cost=cost))
    return s["id"], cost


def stage(folder, workers):
    folder.mkdir(parents=True)
    jobs = list(design())
    files = [HERE / f for f in ("PLAN.md", "PILOT.md", "study.py", "pilot.py")]
    files.extend(
        [
            LAB / "examples/timing_links.rs",
            LAB / "examples/link_learning.rs",
            LAB / "link_learning/schedule.py",
            LAB / "link_learning/study.py",
            LAB / "neural_scaling/runner.py",
            LAB / "temporal_access/study.py",
            LAB / "Cargo.toml",
            LAB / "Cargo.lock",
            CORE / "Cargo.toml",
            *(CORE / "src").rglob("*.rs"),
        ]
    )
    manifest = {
        "jobs": jobs,
        "commits": {
            repo: subprocess.check_output(
                ["git", "-C", CORE.parent / repo, "rev-parse", "HEAD"], text=True
            ).strip()
            for repo in lab.REPOS
        },
        "binary": checksum(ENGINE),
        "original_binary": checksum(BIN),
        "source": {str(f.relative_to(CORE.parent)): checksum(f) for f in files},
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
    src = sources({s["seed"] for s in jobs})
    lab.BIN = ENGINE
    with ThreadPoolExecutor(workers) as pool:
        costs = {}
        for i, (label, cost) in enumerate(
            pool.map(lambda s: run(folder, s, src[s["seed"]]), jobs), 1
        ):
            costs[label] = cost
            if i % 64 == 0 or cost.get("reason"):
                print(i, len(jobs), label, cost, flush=True)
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
