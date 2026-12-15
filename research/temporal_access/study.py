"""LR-0075 E09b. Protocol and execution only. Results never influence a subsequent input."""

import argparse
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
from pathlib import Path

from neural_scaling import runner as lab

HERE = Path(__file__).resolve().parent
LEADS = (1400, 3400, 6400)
ARMS = ("full", "swap", "frozen", "unpaired")
SAMPLES = {"confirm": (range(701, 717), range(81, 85)), "repeat": (range(801, 817), range(91, 95))}
PHASES = ("pre", "early", "rest", "final")


def design(cohort):
    return [
        {"id": f"{arm}-{lead}-{seed}-{family}", "arm": arm, "lead": lead, "seed": seed, "family": family}
        for seed, family, lead, arm in product(*SAMPLES[cohort], LEADS, ARMS)
    ]


def schedule(seed, arm):
    actions, tags = lab.schedule(seed, arm)
    expanded = []
    labels = []
    for action, tag in zip(actions, tags, strict=True):
        expanded.append(action)
        labels.append(tag)
        phase, i, _ = tag
        if phase.endswith("Motor"):
            expanded.append({"probe": True, "motor": i, "input": i * 5})
            labels.append([phase[:-5] + "Both", i, 0])
            if i == 3:
                expanded.append({"probe": True})
                labels.append([phase[:-5] + "Empty", -1, -1])
    return expanded, labels


def request(spec):
    seed = spec["seed"]
    arm = spec["arm"]
    config = lab.base(2, 512, seed, arm, **spec.get("options", {}))
    config["drive"] = lab.dose(2, True, config["port"], config["layout"])
    packets = lab.generate(2, True, spec["family"])
    actions, tags = schedule(seed, arm)
    batch = {"config": config, "stimuli": packets, "actions": actions}
    return {"op": "temporal", "lead_us": spec["lead"], "batch": batch}, tags


def run(folder, spec):
    path = folder / (spec["id"] + ".json.gz")
    try:
        payload, tags = request(spec)
        result, cost = lab.execute(payload)
        b = payload["batch"]
        record = {
            "spec": spec,
            "config": b["config"],
            "actions": b["actions"],
            "tags": tags,
            "stimuli_sha": lab.digest(b["stimuli"]),
            "request_sha": lab.digest(payload),
            "output_sha": lab.digest(result),
            "result": result,
            "cost": cost,
        }
        lab.save(path, record)
        return cost
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, IndexError, OverflowError) as exc:
        cost = {"reason": "harness", "error": repr(exc)}
        lab.save(path, {"spec": spec, "cost": cost})
        return cost


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def manifest(workers, specs, sources):
    def version(*args):
        return subprocess.check_output(args, text=True).strip()

    files = [
        *sources.glob("examples/neural_scaling.rs"),
        *(sources / "examples/neural_scaling").glob("*.rs"),
        *(sources / "neural_scaling").glob("*.py"),
        sources / "neural_scaling/prereg/next.md",
        sources / "Cargo.toml",
        sources / "Cargo.lock",
    ]
    return {
        "commits": {
            r: version("git", "-C", lab.LAB.parents[1] / r, "rev-parse", "HEAD") for r in lab.REPOS
        },
        "rustc": version("rustc", "-V"),
        "build": "cargo build --offline --locked --release --example neural_scaling",
        "backend": "CPU",
        "machine": platform.machine(),
        "python": platform.python_version(),
        "steps": {"motor_us": 1100, "frame_us": 32000, "read_us": 12000, "pause_frames": 2},
        "address_limit_mib": 2048,
        "wall_limit_s": 90,
        "workers": workers,
        "specs": specs,
        "source": {str(p.relative_to(sources)): checksum(p) for p in files},
        "study": {p.name: checksum(p) for p in (HERE / "study.py", HERE / "PLAN.md")},
        "binary": checksum(lab.BIN),
    }


def stage(folder, specs, workers, sources=lab.LAB):
    if len(specs) != len({s["id"] for s in specs}) or workers < 1:
        raise ValueError("invalid design")
    folder.mkdir(exist_ok=False, parents=True)
    metadata = manifest(workers, specs, sources)
    lab.save(folder / "manifest.json", metadata)
    with ThreadPoolExecutor(workers) as pool:
        costs = list(pool.map(lambda spec: run(folder, spec), specs))
    errors = {s["id"]: c for s, c in zip(specs, costs, strict=True) if c.get("reason")}
    lab.save(folder / "failures.json", errors)
    print(
        folder.name,
        len(specs),
        "errors",
        len(errors),
        "cpu_s",
        sum(c.get("cpu_us", 0) for c in costs) / 1e6,
        "peak_kib",
        max(c.get("peak_kib", 0) for c in costs),
        flush=True,
    )
    if errors:
        raise RuntimeError(next(iter(errors.values())))
    if checksum(lab.BIN) != metadata["binary"]:
        raise RuntimeError("binary changed during series")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--pinned", type=Path, help="Local source archive with sim binary")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.pinned:
        lab.BIN = args.pinned / "sim"
    if args.smoke:
        specs = [
            {"id": f"{arm}-{lead}-751-87", "arm": arm, "lead": lead, "seed": 751, "family": 87}
            for lead, arm in product(LEADS, ARMS)
        ]
        stage(args.folder / "smoke", specs, args.workers, args.pinned or lab.LAB)
        return
    for cohort in SAMPLES:
        stage(args.folder / cohort, design(cohort), args.workers, args.pinned or lab.LAB)


if __name__ == "__main__":
    main()
