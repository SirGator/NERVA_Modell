"""Identify the response range for balanced visual order and a first-frame control."""

import json
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean

from .order_task import REVISION, capture, check_family, metrics
from .survey import BASE, ring
from .trials import assemble, collect, read, verify, write

SEEDS = list(range(29048, 29054))


def cases():
    designs = {}
    for delay in (600, 1200, 2400):
        for eye, horizontal, motor, rate, ltd in [
            (0.34, 0.065, 0.060, 0.019, 0.004),
            (0.35, 0.075, 0.035, 0.021, 0.005),
            (0.36, 0.095, 0.035, 0.018, 0.006),
            (0.37, 0.065, 0.030, 0.016, 0.005),
            (0.38, 0.065, 0.025, 0.013, 0.003),
            (0.40, 0.060, 0.020, 0.012, 0.003),
        ]:
            for simple in (False, True):
                tag = "first" if simple else "circle"
                spec = BASE | {
                    "eye": eye,
                    "horizontal": horizontal,
                    "motor": motor,
                    "rate": rate,
                    "depression": ltd,
                }
                designs[f"{tag}-{delay}-{round(eye * 100)}"] = {
                    "delay": delay,
                    "layout": ring(1),
                    "settings": spec,
                    "simple": simple,
                    "conditions": ["ordered", "flat", "first", "last"],
                }
    return designs


def summarize(data):
    groups = {}
    for row in data:
        groups.setdefault(row["description"]["name"], []).append(metrics(row))
    for k, sample in groups.items():
        yield {
            "name": k,
            "n": len(sample),
            **{
                name: {measure: mean(r[name][measure] for r in sample) for measure in group}
                for name, group in sample[0].items()
            },
        }


def series(description, seeds, variants, revision):
    parser = ArgumentParser(description=description)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    if bool(args.binary) != bool(args.folder):
        parser.error("supply both binary and cache directory")
    if args.binary:
        cost = collect(
            args.binary, args.folder, seeds, variants, args.jobs, revision=revision, runner=capture
        )
        print(json.dumps(cost), flush=True)
        data = assemble(args.folder, seeds, variants, revision=revision, checker=check_family)
        write(args.archive, data)
    data = read(args.archive)
    verify(data, seeds, variants, revision=revision, checker=check_family)
    for result in summarize(data):
        print(json.dumps(result), flush=True)


if __name__ == "__main__":
    series(__doc__, SEEDS, cases(), REVISION)
