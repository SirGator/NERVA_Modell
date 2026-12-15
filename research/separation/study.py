"""Physical schedules and paired assignments. This module never reads performance."""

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
BIN = LAB / "target/release/examples/separation"
GROUPS = {
    "delay1": (range(79101, 79109), range(7951, 7955)),
    "delay2": (range(79111, 79119), range(7961, 7965)),
    "pilot": ([79000], [7900]),
    "one": (range(79001, 79009), range(7911, 7915)),
    "two": (range(79011, 79019), range(7921, 7925)),
}
GROUPS.update(
    aba1=GROUPS["one"],
    aba2=GROUPS["two"],
    lag1=(range(79201, 79209), range(7971, 7975)),
    lag2=(range(79211, 79219), range(7981, 7985)),
)
TIMING = (
    "fixed",
    "again",
    "frozen",
    "lock",
    "guard8",
    "guard12",
    "guard16",
    "guard2_short",
    "guard8_short",
    "guard12_short",
    "guard8_again",
    "guard8_shuffle",
)
STANDARD = ("fixed", "lateral")
CROSS = ("fixed", "lateral", "again", "lateral_again", "frozen", "lateral_frozen")
EXTRA = (
    "random",
    "forward",
    "feedback",
    "short",
    "frozen",
    "lateral_frozen",
    "again",
    "lateral_again",
    "shuffle",
    "lateral_shuffle",
    "lock",
    "lateral_lock",
    "free",
    "lateral_free",
    "pool",
    "lateral_pool",
    "swap",
    "share",
    "half",
    "double",
    "home32",
    "home128",
    "slow_check",
    "slow_gate",
    "slow_both",
)
PATHS = tuple(f"{r}_{t}_{b}" for r, t, b in product(("near", "far"), ("fixed", "delay"), (20, 29)))


def spec(group, seed, family, arm, n=256, common=0):
    return dict(
        id=f"{group}-{seed}-{family}-{n}-{common}-{arm}",
        group=group,
        seed=seed,
        family=family,
        arm=arm,
        n=n,
        common=common,
    )


def design(group):
    if group == "reference":
        for seeds, sources in (
            (range(1701, 1707), range(151, 154)),
            (range(1801, 1807), range(161, 164)),
            (range(78001, 78009), range(781, 785)),
            (range(78011, 78019), range(791, 795)),
        ):
            for seed, source in product(seeds, sources):
                yield spec(group, seed, source, "fixed")
        return
    for seed, source in product(*GROUPS[group]):
        if group.startswith("aba"):
            for arm in ("aba", "lateral_aba"):
                yield spec(group, seed, source, arm)
            continue
        if group.startswith("lag"):
            for prefix, arm in product(("", "gap_"), ("fixed", "frozen", "guard16", "guard16_again")):
                yield spec(group, seed, source, prefix + arm)
            continue
        if group.startswith("delay"):
            for arm in TIMING:
                yield spec(group, seed, source, arm)
            continue
        for n, k, arm in product((128, 256, 512), (0, 16, 24), STANDARD):
            yield spec(group, seed, source, arm, n, k)
        for arm in STANDARD:
            yield spec(group, seed, source, arm, 256, 32)
        for arm in EXTRA + PATHS:
            yield spec(group, seed, source, arm)


def setup(s):
    arm, seed, n = s["arm"], s["seed"], s["n"]
    ports = random.Random(s["family"]).sample(range(n), 64)
    random_order = []
    if arm == "random":
        random_order = random.Random(790000 + seed * 10000 + s["family"]).sample(range(n * 8), n * 8)
    inh = (
        "lateral"
        if arm.startswith("lateral") or arm == "short"
        else arm
        if arm in ("forward", "feedback", "random")
        else "base"
    )
    rule = None
    if arm.startswith("slow_") or arm in PATHS or arm in ("swap", "share"):
        rule = dict(
            radius=2.4 if arm.startswith("far_") else 0.9,
            max_in=10,
            confirmations=6 if arm in ("slow_check", "slow_both") else 2,
            window_us=3500,
            delay_us=1500,
            weight=0.4,
            prune_after=12,
        )
    cfg = dict(
        seed=seed,
        n=n,
        ports=ports,
        inhibition=inh,
        random_order=random_order,
        short_term=arm == "short",
        rate=0 if arm.endswith("frozen") else {"half": 0.5, "double": 2}.get(arm, 1),
        protection=arm.endswith("lock"),
        competition=arm.endswith("pool"),
        homeostasis_us={"home32": 32000, "home128": 128000}.get(arm),
        refill=None if arm.endswith(("free", "pool")) else 20 if arm.endswith("_20") else 29,
        wiring=rule,
        delay="_delay_" in arm,
        exchange=arm in ("swap", "share"),
        entry="InputShare"
        if arm == "share"
        else {"FixedDivisor": 4}
        if rule and arm != "swap"
        else "Full",
    )

    arm = arm.removeprefix("gap_")
    if arm.startswith("guard"):
        cfg["lock_schedule"] = dict(
            confirmations=int(arm[5:].split("_")[0]),
            hold_windows=4 if arm.endswith("_short") else 16,
            window_us=3500,
            lock=True,
        )
    return cfg


def request(s):
    arm, common = s["arm"], s["common"]
    settings = setup(s)
    groups = [
        list(range(32)),
        list(range(common)) + list(range(32 + common, 64)),
        list(range(0, 64, 2)),
        list(range(1, 64, 2)),
    ]
    first = s["seed"] % 2
    orders = [first, 1 - first]
    train = [0] * 16 + [int(not arm.endswith("again"))] * 16
    if arm.endswith("shuffle"):
        random.Random(s["family"] + 7900).shuffle(train)
    frames, labels = [], []

    def frame(label, direction=None, probe=False, omit=False, together=False, gate=False):
        pulses = []
        if direction is not None:
            start = orders[direction] if direction < 2 else direction
            for index, t in ((start, 1000), (start ^ 1, 1000 if together else 3000)):
                pulses.extend((port, t) for port in groups[index] if not omit or port % 4)
        frames.append(dict(probe=probe, pulses=pulses, gate=gate, drive=bool(pulses) and not probe))
        labels.append((label, "ab"[direction % 2] if probe else "train"))

    def probe(name, offset=0):
        for d in (offset, offset + 1):
            frame(name, d, probe=True, omit=name == "omit")

    probe("pre")
    interrupted = arm.startswith("gap_")
    for i, d in enumerate(train[:16]):
        if interrupted and i == 8:
            frame("pause")
        frame("learn_a", d)
    probe("early")
    for _ in range(2 - int(interrupted)):
        frame("pause")
    probe("rest")
    every = 4 if arm in ("slow_gate", "slow_both") else 1
    for i, d in enumerate(train[16:], 1):
        frame("learn_b", d, gate=bool(settings["wiring"]) and i % every == 0)
    probe("post")
    for _ in range(8):
        frame("sleep")
    probe("quiet")
    for _ in range(8):
        frame("together", 0, together=True)
    probe("interference")
    probe("omit")
    if s["group"].startswith("aba") or (
        s["group"] in ("pilot", "one", "two") and not common and s["n"] == 256 and arm in CROSS
    ):
        probe("before_c", 2)
        for _ in range(16):
            frame("learn_c", 0 if arm.endswith(("again", "aba")) else 2)
        for _ in range(4):
            frame("rest_c")
        probe("after_c", 2)
        probe("after_ab")
    return dict(setup=settings, frames=frames), labels


def run(folder, s):
    job, labels = request(s)
    record = dict(spec=s, labels=labels, request_sha=lab.digest(job))
    try:
        out, cost = lab.execute(job)
        record.update(result=out, output_sha=lab.digest(out))
    except (OSError, ValueError, TypeError, RuntimeError) as exc:
        cost = dict(reason="host", error=repr(exc))
    lab.save(folder / (s["id"] + ".json.gz"), dict(**record, cost=cost))
    return s["id"], cost


def stage(folder, group, workers):
    folder.mkdir(parents=True)
    jobs = list(design(group))
    lab.BIN = BIN
    files = [
        HERE / "PLAN.md",
        HERE / "TIMING.md",
        HERE / "CHECKS.md",
        *HERE.glob("*.py"),
        LAB / "examples/separation.rs",
        LAB / "examples/aesm/graph.rs",
        LAB / "neural_scaling/runner.py",
        LAB / "neural_scaling/fit_models.py",
        LAB / "selectivity/tables.py",
        LAB / "temporal_access/study.py",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    meta = dict(
        jobs=jobs,
        commits={
            r: subprocess.check_output(
                ["git", "-C", CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        binary=checksum(BIN),
        source={str(f.relative_to(CORE.parent)): checksum(f) for f in files},
        backend="CPU",
        workers=workers,
        python=platform.python_version(),
        machine=platform.machine(),
        rustc=subprocess.check_output(["rustc", "-V"], text=True).strip(),
        build="cargo build --offline --locked --release --example separation",
        wall_limit_s=90,
        address_limit_mib=2048,
    )
    lab.save(folder / "manifest.json.gz", meta)
    with ThreadPoolExecutor(workers) as pool:
        costs = dict(pool.map(lambda s: run(folder, s), jobs))
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    print(group, len(costs), "runs", len(failed), "failures", flush=True)
    if failed or checksum(BIN) != meta["binary"] or len(costs) != len(jobs):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument(
        "--groups", nargs="+", choices=[*GROUPS, "reference"], default=["reference", "one", "two"]
    )
    args = parser.parse_args()
    for group in args.groups:
        stage(args.folder / group, group, args.workers)
