"""LR-0078. Generate physical stimuli, intervention gates and isolated probes."""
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
BANK = LAB / "selective_vm/results/bank.json.gz"
NOVEL = BANK.with_name("novel.json.gz")
BINARY = LAB / "target/release/examples/selectivity"
ARMS = ("fixed", "add", "prune", "both", "swap", "random", "repeat", "repeat_fixed", "frozen")
ENTRY_ARMS = {
    "fixed": ("fixed", "Full"),
    "repeat_fixed": ("repeat_fixed", "Full"),
    "add_full": ("add", "Full"),
    "add_four": ("add", {"FixedDivisor": 4}),
    "add_share": ("add", "InputShare"),
    "swap_full": ("swap", "Full"),
    "swap_four": ("swap", {"FixedDivisor": 4}),
    "swap_share": ("swap", "InputShare"),
    "repeat_share": ("repeat", "InputShare"),
}
EXTRA = ("three", "four")
COHORTS = {
    "one": (range(78001, 78009), range(781, 785)),
    "two": (range(78011, 78019), range(791, 795)),
    "debian": (range(78021, 78027), range(81, 87)),
    "three": (range(78031, 78039), range(801, 805)),
    "four": (range(78041, 78049), range(811, 815)),
    "pilot": ([78000], [780]),
}
VIEWS = ("zoom", "move", "novel", "novel_zoom", "novel_move")


def design(cohort):
    for seed, family, arm in product(*COHORTS[cohort], ENTRY_ARMS if cohort in EXTRA else ARMS):
        yield dict(id=f"{cohort}-{seed}-{family}-{arm}", cohort=cohort, arm=arm,
                   seed=seed, family=family, n=256)


def schedule(s):
    first = s["seed"] % 2
    arm = ENTRY_ARMS[s["arm"]][0] if s["cohort"] in EXTRA else s["arm"]
    frames, tags = [], []

    def put(stage, direction, training=False, gap=2000, cut=None, omit=False, offset=0):
        pulses = [] if direction is None else [(offset + direction, 1000), (offset + 1 - direction, 1000 + gap)]
        exchange = arm in ("swap", "random", "repeat")
        editing = training and stage.startswith("b")
        frames.append(dict(probe=not training, pulses=pulses, omit=omit, drive=training and bool(pulses),
                           form=editing and (exchange or arm in ("add", "both")),
                           prune=editing and (exchange or arm in ("prune", "both")), cut=cut))
        tags.append((stage, "train" if training else ("a" if direction == first else "b")))

    def test(stage, **kwargs):
        for direction in (first, 1 - first):
            put(stage, direction, **kwargs)

    test("pre")
    for i in range(16):
        put(f"a{i+1:02d}", first, True)
    test("early")
    for i in range(2):
        put(f"pause{i+1}", None, True)
    test("rest")
    for i in range(16):
        step = f"b{i+1:02d}"
        put(step, first if arm in ("repeat", "repeat_fixed") else 1 - first, True)
        test(step)
    for cut in ("all", "new", "old"):
        test("cut_" + cut, cut=cut)
    for i in range(8):
        put(f"sleep{i+1}", None, True)
    test("quiet")
    for i in range(8):
        put(f"together{i+1}", first, True, gap=0)
    test("interference")
    test("omit", omit=True)
    if s["cohort"] == "debian":
        for i, stage in enumerate(VIEWS, 1):
            test(stage, offset=2 * i)
    return frames, tags


def request(s, banks):
    ports = random.Random(s["family"]).sample(range(s["n"]), s["n"] // 4)
    images = []
    if s["cohort"] == "debian":
        for bank in banks:
            rows = bank[str(s["family"])]
            images.extend(rows[k]["changes"] for k in (0, 3, 1, 4, 2, 5))
        if len(images) != 12:
            raise ValueError("two Debian families required")
    arm = ENTRY_ARMS[s["arm"]][0] if s["cohort"] in EXTRA else s["arm"]
    mode = {"swap": "ClosestArrival", "random": {"MatchedRandom": {"seed": s["seed"] + 780000}},
            "repeat": "ClosestArrival"}.get(arm)
    frames, tags = schedule(s)
    job = dict(seed=s["seed"], ports=ports, images=images, stdp=s["arm"] != "frozen",
                exchange=mode, frames=frames)
    if s["cohort"] in EXTRA:
        job["entry"] = ENTRY_ARMS[s["arm"]][1]
    return job, tags


def run(folder, spec, banks):
    try:
        job, tags = request(spec, banks)
        result, usage = lab.execute(job)
        record = dict(spec=spec, tags=tags, result=result, request_sha=lab.digest(job),
                      output_sha=lab.digest(result), cost=usage)
    except (OSError, ValueError, TypeError, RuntimeError, KeyError, IndexError) as exc:
        usage = {"reason": "host", "error": repr(exc)}
        record = dict(spec=spec, cost=usage)
    lab.save(folder / (spec["id"] + ".json.gz"), record)
    return spec["id"], usage


def manifest(workers, jobs, files):
    def version(*args):
        return subprocess.check_output(args, text=True).strip()

    sources = [HERE / "PLAN.md", HERE / "ENTRY.md", *HERE.glob("*.py"), LAB / "examples/selectivity.rs",
               LAB / "examples/aesm/graph.rs", LAB / "neural_scaling/runner.py",
               LAB / "neural_scaling/fit_models.py", LAB / "aesm/analysis.py",
               LAB / "Cargo.toml", LAB / "Cargo.lock", CORE / "Cargo.toml", *(CORE / "src").rglob("*.rs")]
    return dict(
        commits={r: version("git", "-C", CORE.parent / r, "rev-parse", "HEAD") for r in lab.REPOS},
        source={str(f.relative_to(CORE.parent)): checksum(f) for f in sources},
        version=version("rustc", "-V"), binary=checksum(BINARY), backend="CPU",
        python=platform.python_version(), machine=platform.machine(),
        build="cargo build --offline --locked --release --example selectivity",
        jobs=jobs, workers=workers, wall_limit_s=90, address_limit_mib=2048,
        banks={f.name: checksum(f) for f in files},
    )


def stage(folder, cohort, workers):
    folder.mkdir(parents=True)
    files = [BANK, NOVEL] if cohort == "debian" else []
    banks = list(map(lab.load, files))
    jobs = list(design(cohort))
    lab.BIN = BINARY
    lab.save(folder / "manifest.json.gz", manifest(workers, jobs, files))
    with ThreadPoolExecutor(workers) as pool:
        costs = dict(pool.map(lambda spec: run(folder, spec, banks), jobs))
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(cohort, len(jobs), "runs", len(failed), "failures", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--cohorts", nargs="+", choices=COHORTS, default=["one", "two", "debian"])
    args = parser.parse_args()
    for cohort in args.cohorts:
        stage(args.folder / cohort, cohort, args.workers)
