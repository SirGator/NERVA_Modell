"""Paired eight-link stress test through the unchanged native budget host."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from neural_scaling import runner as lab
from temporal_access.study import checksum

from .study import BIN, manifest

ARMS = (
    "out",
    "base",
    "frozen",
    "scramble",
    "repeat",
    "noise",
    "train",
    "test",
    "both",
    "both_base",
    "both_frozen",
    "both_scramble",
)
STEPS = 8


def design():
    for series, offset in (("one", 0), ("two", 10)):
        for arm, i, j in product(ARMS, range(1, 5), range(1, 4)):
            seed, family = 84200 + offset + i, 8420 + offset + j
            yield {
                "id": f"{seed}-{family}-{arm}",
                "group": series,
                "arm": arm,
                "seed": seed,
                "family": family,
            }


def schedule(s):
    family, arm = s["family"], s["arm"]
    rng = Random(family)
    cells = rng.sample(range(256), 252)
    fields = [
        [cells[b + i : b + i + 12] + cells[b + 24 : b + 28] for i in (0, 12)] for b in range(0, 252, 28)
    ]
    paths = [[i] for i in (0, 1)]
    for _ in range(STEPS):
        flip = rng.randrange(2)
        for p in paths:
            p.append(p[-1] ^ flip)
    frames, tags = [], []

    def add(pulses, tag=None, cut=()):
        frames.append({"pulses": pulses, "cut": list(cut), "probe": tag is not None})
        tags.append(tag)

    def signal(at, sites, label, jitter):
        gen = Random(f"{family}/{label}")
        return [(at + (gen.randint(-150, 150) if jitter else 0), cell) for cell in sites]

    def probe(step):
        for start, i in product(range(STEPS if step == 0 else min(STEPS, step + 1)), range(2)):
            pulses = signal(
                1000,
                fields[start][paths[i][start]],
                f"probe/{start}/{i}",
                arm == "test" or arm.startswith("both"),
            )
            add(pulses, (step, start, i, "clean"))
            add(pulses[4:], (step, start, i, "omit"))
            if start == 0 and step == STEPS + 1:
                for mode, j in (("cut", i), ("sham", 1 - i)):
                    add(pulses, (step, start, i, mode), fields[1][paths[j][1]][:12])
        add([], (step, 0, 0, "empty"))

    probe(0)
    jitter = arm == "train" or arm.startswith("both")
    noise = Random(f"noise-{family}")
    for b in range(STEPS):
        for rep in range(16):
            for i in rng.sample(range(2), 2):
                j = i ^ (rep % 2 if arm.endswith("scramble") else 0)
                label = f"{b}/{rep}/{i}"
                add(
                    signal(1000, fields[b][paths[i][b]], "a" + label, jitter)
                    + signal(3000, fields[b + 1][paths[j][b + 1]], "b" + label, jitter)
                )
        for t in range(4):
            sites = (
                fields[0][t % 2]
                if arm == "repeat"
                else noise.sample(range(256), 16)
                if arm == "noise"
                else []
            )
            add([(1000, x) for x in sites])
        probe(b + 1)
    for _ in range(30):
        add([])
    probe(STEPS + 1)
    job = {
        "seed": s["seed"],
        "n": 256,
        "contacts": 32768,
        "normalized": True,
        "plastic": not arm.endswith("frozen"),
        "frames": frames,
    }
    limit = {"side": "Outgoing", "factor": 3.0, "protected_fraction": 0.0, "every": 6}
    return (
        {"job": job, "limits": [] if arm.endswith("base") else [limit], "depression": False},
        fields,
        paths,
        tags,
    )


def run(folder, s, prepare=schedule):
    data, *_ = prepare(s)
    record = {"spec": s, "input": lab.digest(data)}
    try:
        out, cost = lab.execute(data)
        if not cost.get("reason"):
            record.update(result=out, output=lab.digest(out))
    except (OSError, ValueError, TypeError, RuntimeError) as err:
        cost = {"reason": "host", "error": repr(err)}
    lab.save(folder / (s["id"] + ".json.gz"), dict(**record, cost=cost))
    return s["id"], cost


def stage(folder, workers):
    folder.mkdir(parents=True)
    jobs = list(design())
    meta = manifest(jobs, workers)
    lab.save(folder / "manifest.json.gz", meta)
    lab.BIN = BIN
    with ThreadPoolExecutor(workers) as pool:
        costs = {}
        for i, (name, cost) in enumerate(pool.map(lambda s: run(folder, s), jobs), 1):
            costs[name] = cost
            if i % 24 == 0:
                print(i, len(jobs), flush=True)
    failed = {k: v for k, v in costs.items() if v.get("reason")}
    lab.save(folder / "failures.json", failed)
    if failed or len(costs) != len(jobs) or checksum(BIN) != meta["binary"]:
        raise RuntimeError("see failure log and binary hash")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=5)
    a = p.parse_args()
    stage(a.folder, a.workers)
