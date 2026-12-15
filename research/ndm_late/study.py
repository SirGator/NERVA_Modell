"""A change in the physical coupling. The live host sees only raster files."""

import argparse
import hashlib
import json
import platform
import select
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from ndm0.host import BIN, CORE, LAB
from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
PROBE = BIN.with_name("ndm_probe")
ACTIONS = ("left", "right", "up", "down", "click", "a", "b")
WORLDS = ("open", "replace", "blocked", "frozen")
LIMIT = ["bash", "-c", 'ulimit -c 0; ulimit -v 2097152; exec "$@"', "ndm"]
HALF = 300


def design():
    for (group, off), i, j in product((("one", 0), ("two", 10)), range(1, 5), range(1, 4)):
        yield {
            "group": group,
            "seed": 85400 + off + i,
            "family": 8540 + off + j,
            "id": f"{group}-{i}-{j}",
        }


def wiring(family):
    rng = Random(family)
    sites = []
    for b in rng.sample(range(12), 7):
        corner = 64 * (b // 4) + 4 * (b % 4)
        sites.append([corner + 16 * (i // 4) + i % 4 for i in range(16)])
    return sites, sorted(rng.sample(range(7), 2))


def allowed(world, step, late):
    # 'step' counts frames already processed. The pending action belongs
    # to the preceding period at the instant of the split.
    if step <= HALF or world == "blocked":
        return not late
    return late or world != "replace"


def reply(p, request, deadline):
    p.stdin.write(json.dumps(request).encode() + b"\n")
    p.stdin.flush()
    if not select.select([p.stdout], [], [], max(0.0, deadline - time.monotonic()))[0]:
        raise TimeoutError("no response in segment")
    return json.loads(p.stdout.readline())


def snapshot(proc, path, end):
    if reply(proc, {"save": str(path)}, end) != {"saved": True}:
        raise ValueError("save failure")
    data = path.read_bytes()
    result = subprocess.run([*LIMIT, PROBE], input=data, capture_output=True, check=True, timeout=10)
    return {**json.loads(result.stdout), "sha256": hashlib.sha256(data).hexdigest()}


def episode(s, world, folder, entry=None):
    sites, late = wiring(s["family"])
    begin = 0 if entry is None else HALF
    if entry is None:
        data = bytearray(16 * 16 * 3)
        pending = None
        command = [
            "--stream",
            str(s["seed"]),
            str(s["family"]),
            "frozen" if world == "frozen" else "joint",
        ]
    else:
        pixels, pending = entry
        data = bytearray(pixels)
        command = ["--resume", folder / "shared-300.ndm"]
    frames = []
    probes = []
    path = folder / "frame.rgb"
    end = time.monotonic() + 90
    with subprocess.Popen([*LIMIT, BIN, *command], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
        try:
            if begin == 0:
                probes.append(snapshot(p, folder / f"{world}-0.ndm", end))
            stop = HALF if world == "shared" else 2 * HALF
            for t in range(begin, stop):
                effect = None
                if pending is not None and allowed(world, t, pending in late):
                    effect = pending
                    for pixel in sites[effect]:
                        for j in range(3 * pixel, 3 * pixel + 3):
                            data[j] ^= 255
                path.write_bytes(data)
                answer = reply(p, {"path": str(path), "width": 16, "height": 16}, end)
                if answer["step"] != t + 1 or answer["pixels"] != (16 if effect is not None else 0):
                    raise ValueError("clock or feedback mismatch")
                name = answer["action"]
                pending = ACTIONS.index(name) if name != "wait" else None
                frames.append({**answer, "effect": effect, "rgb": hashlib.sha256(data).hexdigest()})
                if (t + 1) % 150 == 0:
                    probes.append(snapshot(p, folder / f"{world}-{t + 1}.ndm", end))
            p.stdin.close()
            if p.wait(timeout=5):
                raise RuntimeError("live process exited")
        finally:
            if p.poll() is None:
                p.kill()
    return {"frames": frames, "probes": probes}, (bytes(data), pending)


def run(raw, s):
    start = time.monotonic()
    path = raw / (s["id"] + ".json.gz")
    try:
        with TemporaryDirectory(dir=raw) as tmp:
            directory = Path(tmp)
            shared, entry = episode(s, "shared", directory)
            records = {"shared": shared}
            for world in WORLDS:
                records[world] = episode(s, world, directory, None if world == "frozen" else entry)[0]
            lab.save(path, {"spec": s, "records": records})
    except Exception as e:
        lab.save(
            raw / (s["id"] + ".error.json"), {"spec": s, "type": type(e).__name__, "reason": str(e)}
        )
        raise
    return {"id": s["id"], "seconds": time.monotonic() - start}


def launch(raw, workers):
    raw.mkdir(parents=True)
    jobs = list(design())
    files = [
        *HERE.glob("*.py"),
        HERE / "PLAN.md",
        LAB / "examples/ndm_probe.rs",
        LAB / "examples/ndm0.rs",
        *(LAB / "examples/ndm0").glob("*.rs"),
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        LAB / "neural_scaling/runner.py",
        LAB / "ndm0/host.py",
        LAB / "ndm0/endpoints.py",
        LAB / "temporal_access/study.py",
    ]
    meta = {
        "jobs": jobs,
        "hashes": {str(x.relative_to(LAB)): checksum(x) for x in files},
        "commits": {
            r: subprocess.check_output(
                ["git", "-C", CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "programs": {x.name: checksum(x) for x in (BIN, PROBE)},
        "backend": "CPU release",
        "python": platform.python_version(),
        "rust": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "workers": workers,
    }
    lab.save(raw / "manifest.json", meta)
    with ThreadPoolExecutor(workers) as pool:
        elapsed = []
        for r in pool.map(lambda s: run(raw, s), jobs):
            print(r, flush=True)
            elapsed.append(r)
    if any(checksum(x) != meta["programs"][x.name] for x in (BIN, PROBE)):
        raise ValueError("changed native host")
    lab.save(raw / "resources.json", elapsed)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("--workers", type=int, default=5)
    a = p.parse_args()
    launch(a.raw, a.workers)
