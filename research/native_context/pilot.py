"""Reproduce the exploratory parameter screen on isolated pilot starts."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from ndm0.host import execute
from selectivity.tables import write

from .schedule import WINDOW_US, response
from .study import BIN, HERE, LIMIT, assert_that

CASES = (
    (990000, 990700),
    (990001, 990700),
    (990000, 990701),
)


def measure(job):
    (contexts, cue_count, gap, delay, repetitions), (seed, family) = job
    rng = Random(family)
    coords = rng.sample(range(256), 256)
    groups = (coords[:contexts], coords[32 : 32 + contexts])
    cue = coords[64 : 64 + cue_count]
    outputs = (coords[96:112], coords[112:128])
    t1 = 1000
    t2 = t1 + gap
    t3 = t2 + delay

    def frame(*stimuli, probe=False):
        pulses = sorted((t, i) for t, cells in stimuli for i in cells)
        return {"probe": probe, "pulses": pulses, "cut": []}

    frames = []
    for _ in range(repetitions):
        order = [0, 1]
        rng.shuffle(order)
        for i in order:
            frames.append(frame((t1, groups[i]), (t2, cue), (t3, outputs[i])))
    for group, shared in product((*groups, []), (cue, [])):
        frames.append(frame((t1, group), (t2, shared), probe=True))

    observed, cost = execute(
        {"seed": seed, "plastic": True, "frames": frames}, LIMIT, BIN
    )
    assert_that(observed is not None, f"Pilot failed {job} {cost}")
    start = t1 + 1500
    end = t2 + 3000
    answers = []
    for r in observed["events"][-6:]:
        inside = [
            (t + WINDOW_US[0] - start, i) for t, i in r["spikes"] if start <= t <= end
        ]
        answers.append(response(inside, outputs)[1])
    dual = answers[0] == 0 and answers[2] == 1
    conjunction = dual and all(answers[i] < 0 for i in (1, 3, 4, 5))
    return dual, conjunction


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "results/pilot.csv")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    specs = list(
        product((6, 8, 10, 12, 16), (4, 6, 8), (450, 1250), (1600, 2000), (12, 20))
    )
    rows = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(measure, product(specs, CASES)))
        for i, config in enumerate(specs):
            group = results[i * len(CASES) : (i + 1) * len(CASES)]
            rows.append(
                dict(
                    zip(
                        ("context", "cue", "gap_us", "delay_us", "repetitions"),
                        config,
                        strict=True,
                    ),
                    dual=sum(x for x, _ in group),
                    conjunction=sum(y for _, y in group),
                )
            )
    chosen = max(rows, key=lambda x: (x["conjunction"], x["dual"]))
    print("Selected pilot parameters", chosen)
    write(args.out, rows)


if __name__ == "__main__":
    main()
