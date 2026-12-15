"""LR-0077. Paired inputs and simulator execution only, no outcome feedback."""

import argparse
import platform
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
CORE = LAB.parents[1] / "NERVA"
BANK = LAB / "neural_scaling/results/bank.json.gz"
BINARY = LAB / "target/release/examples/aesm"
COHORTS = {
    "confirm": (range(1701, 1707), range(151, 154)),
    "repeat": (range(1801, 1807), range(161, 164)),
    "debian": (range(1901, 1907), range(71, 75)),
    "morph": (range(2001, 2007), range(171, 174)),
}
MODES = {"fixed": (False, False), "lag": (False, True), "edge": (True, False), "both": (True, True)}
BUDGETS = {"free": None, "low": 20, "mid": 29}
FRAMES = ("pre", "early", "rest", "post", "quiet", "interference")


def spec(cohort, n, mixed, seed, family, arm, budget="mid"):
    structure, delay = MODES.get(arm, (arm != "frozen", arm != "frozen"))
    return {
        "id": f"{n}-{int(mixed)}-{seed}-{family}-{arm}-{budget}",
        "cohort": cohort,
        "seed": seed,
        "family": family,
        "n": n,
        "mixed": mixed,
        "arm": arm,
        "budget": budget,
        "stdp": arm not in ("frozen", "development"),
        "wiring": structure,
        "delay": delay,
        "lock": {"protect": False, "lock": True}.get(arm),
        "refill": 21 if budget == "extra" else BUDGETS[budget],
        "growth": arm in ("birth", "mobile_birth", "left", "right"),
        "mobile": arm in ("mobile", "mobile_birth", "left", "right"),
        "center": {"left": 0.5, "right": 1.5}.get(arm),
    }


def design(cohort):
    out = []
    if cohort == "morph":
        for seed, family in product(*COHORTS[cohort]):
            key = (cohort, 128, True, seed, family)
            out.extend(
                spec(*key, a, "low") for a in ("both", "mobile", "birth", "mobile_birth", "left", "right")
            )
            out.extend(spec(*key, "mobile_birth", b) for b in ("extra", "mid"))
        return out
    dimensions = [(256, True)] if cohort == "debian" else list(product((128, 256), (False, True)))
    for (n, mixed), seed, family in product(dimensions, *COHORTS[cohort]):
        key = cohort, n, mixed, seed, family
        out.extend(spec(*key, a, b) for a, b in product(MODES, BUDGETS))
        out.append(spec(*key, "frozen"))
        if cohort != "debian":
            out.extend(spec(*key, a) for a in ("development", "no_drive", "again"))
            if n == 256 and mixed:
                out.extend(spec(*key, a) for a in ("protect", "lock"))
    return out


def stationary(specs):
    """The complete historical design remains available for table validation."""
    return [s for s in specs if not s["mobile"]]


def pilot():
    return [
        spec("pilot", n, mixed, s, f, arm, b)
        for n, mixed, s, f in ((128, False, 1601, 141), (256, True, 1602, 142))
        for arm, b in (
            ("fixed", "free"),
            ("both", "free"),
            ("both", "mid"),
            ("both", "low"),
            ("frozen", "mid"),
            ("development", "mid"),
            ("protect", "mid"),
            ("lock", "mid"),
            ("left", "low"),
            ("mobile_birth", "mid"),
        )
    ]


def schedule(s):
    first = s["seed"] % 2
    frames, tags = [], []

    def put(stage, index, direction=None, test="train", gap=2000):
        mode = test != "train"
        images = 2 if test == "zoom" else 0
        frame = {
            "probe": mode,
            "gap": gap,
            "first": None if direction is None else images + direction,
            "second": None if direction is None else images + 1 - direction,
            "omit": test == "omit",
            "drive": not mode and direction is not None and s["arm"] != "no_drive",
        }
        frames.append(frame)
        tags.append((stage, index, test))

    def probe(stage):
        tests = ["clean", "omit"]
        if stage == "interference" and s["cohort"] == "debian":
            tests.append("zoom")
        for variant, i in product(tests, range(2)):
            put(stage, i, first ^ i, variant)

    probe("pre")
    for stage, count, direction, after in (
        ("learn_a", 16, first, "early"),
        ("pause", 2, None, "rest"),
        ("learn_b", 16, first if s["arm"] == "again" else 1 - first, "post"),
        ("sleep", 8, None, "quiet"),
        ("together", 8, first, "interference"),
    ):
        for i in range(count):
            put(stage, i, direction, gap=0 if stage == "together" else 2000)
        probe(after)
    return frames, tags


def request(s, bank):
    cfg = {
        k: s[k]
        for k in (
            "seed",
            "n",
            "mixed",
            "delay",
            "wiring",
            "stdp",
            "refill",
            "lock",
            "mobile",
            "growth",
            "center",
        )
    }
    ports = random.Random(s["family"]).sample(range(s["n"]), s["n"] // 4)
    images = []
    if s["cohort"] == "debian":
        packets = bank[str(s["family"])]
        images = [packets[i]["changes"] for i in (0, 5, 1, 6)]
    frames, tags = schedule(s)
    payload = {"cfg": cfg, "ports": ports, "images": images, "frames": frames}
    if s.get("restore"):
        payload["restore_weights"] = True
    return payload, tags


def run(folder, s, bank):
    path = folder / (s["id"] + ".json.gz")
    try:
        job, tags = request(s, bank)
        result, cost = lab.execute(job)
        record = {
            "spec": s,
            "tags": tags,
            "request_sha": lab.digest(job),
            "output_sha": lab.digest(result),
            "ports": job["ports"],
            "result": result,
            "cost": cost,
        }
        lab.save(path, record)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, IndexError, OverflowError) as exc:
        cost = {"reason": "harness", "error": repr(exc)}
        lab.save(path, {"spec": s, "cost": cost})
    return cost


def sources():
    files = [
        *HERE.glob("*.py"),
        HERE / "PLAN.md",
        HERE / "DEVELOPMENT.md",
        HERE / "RECALL.md",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        LAB / "examples/aesm.rs",
        *(LAB / "examples/aesm").glob("*.rs"),
        LAB / "neural_scaling/runner.py",
        LAB / "neural_scaling/fit_models.py",
        LAB / "temporal_access/study.py",
        *(CORE / "src").rglob("*.rs"),
    ]
    return {str(p.relative_to(CORE.parent)): checksum(p) for p in files}


def manifest(workers, groups):
    def version(*args):
        return subprocess.check_output(args, text=True).strip()

    return {
        "commits": {r: version("git", "-C", CORE.parent / r, "rev-parse", "HEAD") for r in lab.REPOS},
        "source": sources(),
        "archive": checksum(BANK),
        "rustc": version("rustc", "-V"),
        "build": "cargo build --offline --locked --release --example aesm",
        "binary": checksum(lab.BIN),
        "backend": "CPU",
        "machine": platform.machine(),
        "python": platform.python_version(),
        "workers": workers,
        "address_limit_mib": 2048,
        "wall_limit_s": 90,
        "groups": groups,
    }


def stage(folder, groups, workers):
    folder.mkdir(exist_ok=False, parents=True)
    metadata = manifest(workers, groups)
    lab.save(folder / "manifest.json", metadata)
    bank = lab.load(BANK)
    for name, specs in groups.items():
        dest = folder / name
        dest.mkdir()
        if len(specs) != len({s["id"] for s in specs}):
            raise ValueError("duplicate spec")
        with ThreadPoolExecutor(workers) as pool:
            costs = list(pool.map(lambda s, dest=dest: run(dest, s, bank), specs))
        errors = {s["id"]: c for s, c in zip(specs, costs, strict=True) if c.get("reason")}
        lab.save(dest / "failures.json", errors)
        print(
            name,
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
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    lab.BIN = args.binary.resolve()
    groups = {"pilot": pilot()} if args.pilot else {c: design(c) for c in COHORTS}
    stage(args.folder, {c: stationary(specs) for c, specs in groups.items()}, args.workers)


if __name__ == "__main__":
    main()
