"""External 64x64 display using the same unmodified local RGB stream as Debian."""

import argparse
import json
import random
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_choice.analysis import check, interval
from ndm_desktop.model import exchange
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

from .study import BIN, HERE

ACTIONS = ("left", "right", "up", "down", "click", "a", "b", "wait")
ARMS = ("joint", "blind", "frozen")
LIGHT = (24, 165)


def design():
    return list(product(range(87501, 87505), range(8751, 8754), LIGHT, ARMS))


def layout(family):
    rng = random.Random(family)
    sites = rng.sample(range(256), 199)
    a = rng.sample(range(7), 7)
    return sites, (a[:3], a[3:], a[2:5])


def cue(t):
    return 1 if t // 20 % 2 else 2 if 240 <= t < 480 else 0


def display(sites, light):
    def index(site):
        return 3 * (256 * (site // 16) + 4 * (site % 16))

    images = []
    for c in range(3):
        rgb = bytearray([light]) * (64 * 64 * 3)
        for site in sites[c * 64 : (c + 1) * 64]:
            for y in range(4):
                i = index(site) + 192 * y
                rgb[i : i + 12] = bytes([light + 90]) * 12
        images.append(rgb)
    return images, [index(i) for i in sites[192:]]


def run_trial(job):
    seed, family, light, arm = job
    sites, gates = layout(family)
    images, addresses = display(sites, light)
    start = time.monotonic()
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "screen"
        with subprocess.Popen(
            [BIN, "--stream", str(seed), str(family), arm],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            cwd=tmp,
        ) as proc:
            try:
                steps = []
                for t in range(720):
                    c = cue(t)
                    path.write_bytes(images[c])
                    r = exchange(proc, {"width": 64, "height": 64, "path": str(path)})
                    check(r["step"] == t + 1 and r["mode"] == arm, "stream")
                    action = ACTIONS.index(r["action"])
                    steps.append([action, r["hash"], r["pixels"], r["fields"]])
                    if action in gates[c]:
                        idx = addresses[action]
                        for image in images:
                            image[idx : idx + 3] = (
                                bytes([2 * light + 90 - image[idx]]) * 3
                            )
                proc.stdin.close()
                check(proc.wait(timeout=10) == 0, "failed stream")
            finally:
                if proc.poll() is None:
                    proc.kill()
    return {
        "job": job,
        "steps": steps,
        "sha": runner.digest(steps),
        "wall_ms": round(1000 * (time.monotonic() - start)),
    }


def attempt(job):
    try:
        return run_trial(job)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        return {"job": job, "error": str(e)}


def measure(folder):
    folder.mkdir(parents=True, exist_ok=False)
    sources = [BIN, HERE / "OFFSET.md", Path(__file__)]
    info = {p.name: checksum(p) for p in sources}
    with ThreadPoolExecutor(6) as pool, (folder / "progress.jsonl").open("xb") as f:
        for record in pool.map(attempt, design()):
            f.write(runner.encode(record) + b"\n")
            f.flush()
    records = [
        json.loads(row) for row in (folder / "progress.jsonl").read_bytes().splitlines()
    ]
    runner.save(folder / "offset.json.gz", {"source": info, "records": records})
    check(all("error" not in r for r in records), "failed offset runs")


def analyze(folder):
    data = runner.load(folder / "offset.json.gz")
    check(
        [tuple(r["job"]) for r in data["records"]] == design(),
        "unpaired offset histories",
    )
    check(data["source"]["OFFSET.md"] == checksum(HERE / "OFFSET.md"), "plan")
    check(data["source"]["offset.py"] == checksum(Path(__file__)), "script")
    check(
        data["source"]["ndm2"]
        == runner.load(HERE / "results" / "manifest.json.gz")["binary"],
        "different host",
    )
    rows = []
    prefixes = {}
    for record in data["records"]:
        seed, family, light, arm = record["job"]
        _, gates = layout(family)
        steps = record["steps"]
        check(len(steps) == 720 and runner.digest(steps) == record["sha"], "history")
        hits = []
        for t, (a, _, px, fields) in enumerate(steps):
            change = 2048 if t % 20 == 0 else 0
            check(px == (4096 if t == 0 else change + hits[-1]), "pixel accounting")
            check(
                a in range(8)
                and len(fields) == 7
                and all(0 <= n <= 16 for n in fields),
                "output",
            )
            hits.append(int(a in gates[cue(t)]))
        prefixes[seed, family, light, arm] = [(a, h) for a, h, *_ in steps]
        rows.append(
            {
                "seed": seed,
                "family": family,
                "light": light,
                "arm": arm,
                "ticks": 240,
                "hits": sum(hits[480:]),
                "fields": sum(steps[-1][3]),
                "max_fields": max(steps[-1][3]),
            }
        )
    for r in rows:
        k = (r["seed"], r["family"])
        key = (*k, r["light"], r["arm"])

        def mismatches(other, key=key):
            return sum(
                x != y for x, y in zip(prefixes[key], prefixes[other], strict=True)
            )

        r["versus_other_light"] = mismatches((*k, sum(LIGHT) - r["light"], r["arm"]))
        r["versus_blind"] = mismatches((*k, r["light"], "blind"))
    contrasts = []
    for light in LIGHT:
        a, b = [
            crossed(
                [r for r in rows if r["light"] == light and r["arm"] == arm],
                lambda x: x["hits"] / 240,
            )
            for arm in ("joint", "blind")
        ]
        contrasts.append({"light": light, **interval(a - b)})
    return {"offset": rows, "offset_effects": contrasts}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--measure", type=Path)
    p.add_argument("--repeat", type=Path)
    args = p.parse_args()
    root = HERE / "results"
    if args.measure:
        root = args.measure
        measure(root)
    tables = analyze(root)
    for name, rows in tables.items():
        dest = root / (name + ".csv")
        if args.measure:
            write(dest, rows)
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / dest.name
            write(out, rows)
            check(out.read_bytes() == dest.read_bytes(), "offset table")
    if args.repeat:
        check(analyze(args.repeat) == tables, "replay mismatch")
        sha = [
            [r["sha"] for r in runner.load(p / "offset.json.gz")["records"]]
            for p in (root, args.repeat)
        ]
        check(sha[0] == sha[1], "offset replay")
    print(tables["offset_effects"])
