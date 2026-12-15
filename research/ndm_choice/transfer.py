"""Additional equal-change experiment. Two physical worlds resume the same clock."""

import argparse
import hashlib
import itertools
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_late.study import ACTIONS, LIMIT, reply, wiring
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

from .analysis import check, interval
from .study import BIN, HERE

MODES = ("joint", "adapt", "blind")
WORLD = ("unchanged", "swap")


def design():
    for s, f, mode in itertools.product(range(86301, 86305), range(8631, 8634), MODES):
        yield {"seed": s, "family": f, "arm": mode}


def segment(folder, job, world, data=None, pending=-1):
    sites, pair = wiring(job["family"])
    filename = folder / "frame.rgb"
    saved = folder / "prefix.ndm"
    if world == "prefix":
        data = bytes(768)
        args = ["--stream", str(job["seed"]), str(job["family"]), job["arm"]]
        steps = range(1, 201)
    else:
        args = ["--resume", saved]
        steps = range(201, 501)
    pixels = bytearray(data)
    log = []
    end = time.monotonic() + 120
    with subprocess.Popen(
        [*LIMIT, BIN, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as p:
        try:
            for t in steps:
                effect = pending
                if world == "swap" and t <= 400 and effect in pair:
                    effect = sum(pair) - pending
                if effect != -1:
                    for i in sites[effect]:
                        for j in range(3 * i, 3 * i + 3):
                            pixels[j] ^= 255
                filename.write_bytes(pixels)
                r = reply(p, {"path": str(filename), "width": 16, "height": 16}, end)
                check(r["step"] == t and r["mode"] == job["arm"], "resume")
                pending = -1 if r["action"] == "wait" else ACTIONS.index(r["action"])
                log.append(
                    [
                        pending,
                        effect,
                        r["pixels"],
                        r["hash"],
                        hashlib.sha256(pixels).hexdigest(),
                    ]
                )
            if world == "prefix":
                check(reply(p, {"save": str(saved)}, end) == {"saved": True}, "save")
            p.stdin.close()
            check(p.wait(timeout=10) == 0, "native error")
        finally:
            if p.poll() is None:
                p.kill()
    return log, bytes(pixels), pending


def trial(job):
    start = time.monotonic()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        prefix, pixels, pending = segment(folder, job, "prefix")
        state = checksum(folder / "prefix.ndm")
        results = {}
        for world in WORLD:
            check(checksum(folder / "prefix.ndm") == state, "modified prefix")
            results[world] = segment(folder, job, world, pixels, pending)[0]
    return {
        "job": job,
        "checkpoint": state,
        "prefix": prefix,
        "results": results,
        "wall_s": time.monotonic() - start,
    }


def launch(path, workers):
    path.mkdir(parents=True)
    records = {
        "binary": checksum(BIN),
        "plan": checksum(HERE / "TRANSFER.md"),
        "source": checksum(Path(__file__)),
        "workers": workers,
        "data": [],
    }
    with ThreadPoolExecutor(workers) as pool:
        futures = [(j, pool.submit(trial, j)) for j in design()]
        for job, f in futures:
            try:
                records["data"].append(f.result())
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
                records["data"].append({"job": job, "error": repr(e)})
            runner.save(path / "transfer.json.gz", records)
    check(records["binary"] == checksum(BIN), "binary change")


def analyze(path):
    archive = runner.load(path / "transfer.json.gz")
    check([r["job"] for r in archive["data"]] == list(design()), "transfer design")
    out = []
    for r in archive["data"]:
        job = r["job"]
        check("error" not in r, str(job))
        sites, pair = wiring(job["family"])
        for world in WORLD:
            pending = -1
            pixels = bytearray(768)
            stream = r["prefix"] + r["results"][world]
            check(len(stream) == 500 and len(r["prefix"]) == 200, "incomplete trial")
            for t, (a, e, n, _, image) in enumerate(stream, 1):
                change = world == "swap" and 200 < t <= 400 and pending in pair
                check(e == (sum(pair) - pending if change else pending), "wrong action")
                check(n == (16 if pending != -1 else 0), "unequal input")
                if e != -1:
                    for i in sites[e]:
                        pixels[3 * i : 3 * i + 3] = bytes([255 - pixels[3 * i]]) * 3
                check(hashlib.sha256(pixels).hexdigest() == image, "wrong image")
                pending = a
        for start in (200, 350, 400, 450):
            row = dict(**job, start=start + 1)
            for world in WORLD:
                acts = [r[0] for r in r["results"][world][start - 200 : start - 150]]
                row[world] = sum(a in pair for a in acts)
                row[world + "_wait"] = acts.count(-1)
            out.append(row)
    summary = []
    for start in (201, 351, 401, 451):
        diffs = {}
        for arm in MODES:
            batch = [r for r in out if r["arm"] == arm and r["start"] == start]
            diffs[arm] = crossed(batch, lambda r: (r["swap"] - r["unchanged"]) / 50)
            summary.append(dict(start=start, arm=arm, **interval(diffs[arm])))
        for arm in MODES[1:]:
            summary.append(
                dict(
                    start=start,
                    arm="joint-" + arm,
                    **interval(diffs["joint"] - diffs[arm]),
                )
            )
    return out, summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, choices=range(1, 13))
    args = p.parse_args()
    if args.workers:
        launch(args.folder, args.workers)
    sessions, estimates = analyze(args.folder)
    if args.workers:
        write(args.folder / "transfer.csv", sessions)
        write(args.folder / "transfer_effects.csv", estimates)
    else:
        with TemporaryDirectory() as d:
            for name, data in (
                ("transfer.csv", sessions),
                ("transfer_effects.csv", estimates),
            ):
                write(Path(d) / name, data)
                check(
                    (Path(d) / name).read_bytes() == (args.folder / name).read_bytes(),
                    name,
                )
    print(estimates[:5])
