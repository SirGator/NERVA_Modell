"""The scheduler owns the labels. Only the Rust process advances the neurons."""

import gzip
import json
import os
import platform
import random
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from functools import cache, lru_cache
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryFile

ROOT = Path(__file__).resolve().parent
LAB = ROOT.parent
BIN = LAB / "target/release/examples/neural_scaling"
REPOS = ("NERVA", "NERVA_Modell", "NERVA_Math")
ARMS = {
    "full": (True, True),
    "tissue": (False, True),
    "eye": (True, False),
    "frozen": (False, False),
    "match": (False, False),
    "shuffle": (True, True),
    "unpaired": (True, True),
    "swap": (True, True),
    "legacy": (False, True),
    "no_rest": (True, True),
}


def encode(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


def digest(x):
    return sha256(encode(x)).hexdigest()


def save(path, data):
    raw = encode(data)
    if path.suffix == ".gz":
        raw = gzip.compress(raw, 2, mtime=0)
    temp = path.with_suffix(".part")
    temp.write_bytes(raw)
    temp.replace(path)


def load(path):
    if path.suffix == ".gz":
        return json.loads(gzip.decompress(path.read_bytes()))
    return json.loads(path.read_bytes())


def execute(request, snapshot=None):
    """No other child processes are included in resource accounting."""
    with TemporaryFile() as inp, TemporaryFile() as out, TemporaryFile() as err:
        inp.write(encode(request))
        inp.seek(0)
        env = os.environ.copy()
        env.pop("NSCRD_SAVE", None)
        if snapshot:
            env["NSCRD_SAVE"] = str(snapshot)
        t = time.monotonic()
        child = subprocess.Popen(
            ["bash", "-c", 'ulimit -c 0; ulimit -v 2097152; exec "$1"', "nscrd", BIN],
            stdin=inp,
            stdout=out,
            stderr=err,
            env=env,
        )
        killed = False
        while True:
            pid, status, usage = os.wait4(child.pid, os.WNOHANG)
            if pid:
                break
            if time.monotonic() - t > 90:
                killed = True
                child.kill()
            time.sleep(0.002)
        child.returncode = os.waitstatus_to_exitcode(status)
        cost = {
            "wall_us": round((time.monotonic() - t) * 1e6),
            "cpu_us": round((usage.ru_utime + usage.ru_stime) * 1e6),
            "peak_kib": usage.ru_maxrss,
            "exit": child.returncode,
        }
        if child.returncode:
            err.seek(0)
            problem = err.read(1024).decode(errors="replace")
            return None, dict(
                cost,
                reason="timeout" if killed else "memory" if "allocation" in problem else "native",
                stderr=problem,
            )
        out.seek(0)
        return json.load(out), cost


@lru_cache(maxsize=32)
def generate(p, scaled, family):
    result, cost = execute({"op": "generate", "factor": p, "scaled": scaled, "seed": family})
    if not result:
        raise RuntimeError(cost)
    return result


def base(p, n, seed, arm="full", layout="RepeatedBranches", **extra):
    eye, tissue = ARMS[arm]
    c = {
        "n": n,
        "degree": 16,
        "port": 64,
        "width": 160 * p,
        "height": 100 * p,
        "seed": seed,
        "layout_seed": seed + 710000,
        "layout": layout,
        "legacy": arm == "legacy",
        "drive": 1.0,
        "weight": 0.43,
        "inhibition": 0.2,
        "delay": 0,
        "local": 0.5,
        "span": 1.0,
        "adaptation": 0.08,
        "gain": False,
        "retina": eye,
        "tissue": tissue,
        "consolidate": arm != "no_rest",
        "shift": 0,
        "depth": 0.0,
    }
    c.update(extra)
    return c


def meter(config, packets):
    cfg = dict(config, drive=1.0)
    result, cost = execute({"op": "meter", "config": cfg, "stimuli": packets})
    if not result:
        raise RuntimeError(cost)
    return [sorted(row, reverse=True)[cfg["port"] // 4 - 1] for row in result]


@cache
def dose(p, scaled, port, layout):
    # Same six draws per calibration family. No probing of test packets.
    levels = []
    for family in (11, 12, 13):
        frames = generate(p, scaled, family)
        for seed in (51, 52):
            levels.extend(
                meter(
                    base(p, max(512, 4 * port), seed, layout=layout, port=port),
                    [frames[5 * i + j] for i in range(4) for j in (0, 1)],
                )
            )
    if median(levels) <= 0:
        raise ValueError("unidentifiable dose")
    return 1 / median(levels)


def schedule(seed, arm, passes=2, lesion=None, growth=None, context=False, quiet=2, short=False):
    """Probe actions run on independent forks, including their afferent traces."""
    actions, tags = [], []
    rng = random.Random(seed + 144071)

    def put(stage, i=-1, view=-1, **action):
        actions.append(action)
        tags.append([stage, i, view])

    def memory(name):
        for i in range(4):
            put(name + "Image", i, 0, input=5 * i, probe=True)
            put(name + "Motor", i, motor=i, probe=True)

    def visual(name):
        for i in range(6):
            for j in range(5) if name == "post" else (0, 2):
                put(name, i, j, input=i * 5 + j, probe=True)

    if not short:
        visual("pre")
        memory("pre")
    for block, st in enumerate(("A", "B")):
        examples = [
            (i, v) for _ in range(passes) for i in rng.sample([2 * block, 2 * block + 1], 2) for v in (0, 1)
        ]
        if arm == "shuffle":
            rng2 = random.Random(580932 + seed + block)
            rng2.shuffle(examples)
        for i, v in examples:
            put(
                "learn" + st,
                i,
                v,
                input=i * 5 + v,
                motor=None if arm == "unpaired" else i ^ int(arm == "swap"),
                learn=True,
            )
        if block == 0:
            if not short:
                memory("early")
            for _ in range(quiet):
                put("pause", rest=True)
            if not short:
                memory("rest")
            if growth:
                put("growth", growth=growth)
    if lesion is not None:
        put("cut", lesion=lesion)
    memory("final")
    visual("post")
    put("blank", probe=True)
    if context:
        for i in range(4):
            # Two ordered alternatives for one simultaneous physical pair.
            put("pair", i, input=30 + i // 2, motor=i, probe=True)
            put("partner", i, input=32 + i, probe=True)
    return actions, tags


def run_case(spec, root, bank=None):
    key = spec["id"]
    path = root / (key + ".json.gz")
    try:
        p, scaled, seed, family = (spec[x] for x in ("p", "scaled", "seed", "family"))
        config = base(p, spec["n"], seed, spec["arm"], **spec["options"])
        if bank is None:
            inputs = generate(p, scaled, family)
            config["drive"] = dose(p, scaled, config["port"], config["layout"]) * spec["factor"]
        else:
            inputs = bank[str(family)]
            config["drive"] = spec["factor"]
        actions, tags = schedule(seed, spec["arm"], **spec["schedule"])
        batch = {
            "config": config,
            "stimuli": inputs,
            "actions": actions,
            "checkpoint": spec.get("checkpoint"),
        }
        snap = root / (key + ".bin") if spec.get("checkpoint") is not None else None
        result, cost = execute({"op": "run", "batch": batch}, snap)
        record = {
            "spec": spec,
            "config": config,
            "tags": tags,
            "actions": actions,
            "stimulus_sha": digest(inputs),
            "schedule_sha": digest(actions),
            "cost": cost,
            "result": result,
        }
        if snap and snap.exists():
            record["snapshot_sha"] = sha256(snap.read_bytes()).hexdigest()
        if result is not None:
            record["audit"] = result.pop("audit")
            record["spikes_sha"] = digest([w.get("spikes") for w in result["events"]])
            record["output_sha"] = digest(result)
        save(path, record)
        return cost
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, IndexError, OverflowError) as exc:
        cost = {"reason": "harness", "stderr": repr(exc)}
        save(path, {"spec": spec, "result": None, "cost": cost})
        return cost


def case(name, p, n, scaled, seed, family, arm="full", factor=1.0, schedule=None, **options):
    return {
        "id": f"{name}-{seed}-{family}",
        "group": name,
        "p": p,
        "n": n,
        "scaled": scaled,
        "seed": seed,
        "family": family,
        "arm": arm,
        "factor": factor,
        "options": options,
        "schedule": schedule or {},
    }


def stage(root, specs, jobs, bank=None):
    root.mkdir(exist_ok=False, parents=True)
    if not specs or len({s["id"] for s in specs}) != len(specs):
        raise ValueError("empty or duplicated run identifiers")

    def version(*args):
        return subprocess.check_output(args, text=True).strip()

    metadata = {
        "commits": {r: version("git", "-C", str(LAB.parents[1] / r), "rev-parse", "HEAD") for r in REPOS},
        "binary_sha": sha256(BIN.read_bytes()).hexdigest(),
        "backend": "CPU release --offline --locked",
        "rustc": version("rustc", "-V"),
        "host": platform.machine(),
        "workers": jobs,
        "specs": specs,
        "bank_sha": digest(bank),
        "rules": "LR-0074",
        "wall_limit_s": 90,
        "address_limit_mib": 2048,
        "core_sha": sha256((LAB.parents[1] / "NERVA/src/development/retina.rs").read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "machine": platform.platform(),
        "source": {
            str(f.relative_to(LAB)): sha256(f.read_bytes()).hexdigest()
            for f in [
                *ROOT.glob("*.py"),
                LAB / "examples/neural_scaling.rs",
                *(LAB / "examples/neural_scaling").glob("*.rs"),
                LAB / "Cargo.toml",
                LAB / "Cargo.lock",
                *ROOT.glob("prereg/*.md"),
                ROOT / "PLAN.md",
            ]
        },
    }
    save(root / "manifest.json", metadata)
    with ThreadPoolExecutor(jobs) as pool:
        costs = list(pool.map(lambda spec: run_case(spec, root, bank), specs))
    errors = {s["id"]: c for s, c in zip(specs, costs) if "reason" in c}
    save(root / "failures.json", errors)
    print(
        root.name,
        len(specs),
        "failures",
        len(errors),
        "peak KiB",
        max(c.get("peak_kib", 0) for c in costs),
        "max s",
        max(c.get("wall_us", 0) for c in costs) / 1e6,
        flush=True,
    )
    if errors:
        raise RuntimeError(next(iter(errors.values())))
