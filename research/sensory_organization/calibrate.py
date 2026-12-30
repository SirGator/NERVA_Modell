"""Engineering series, excluded from every subsequent comparison."""

import json
from argparse import ArgumentParser
from pathlib import Path

from .scores import overview
from .trials import NETWORK, assemble, collect, read, verify, write

SEEDS = list(range(29002, 29010))


def variants():
    result = {}

    def add(name, eye, horizontal, motor, rate, turns=6, eye_plastic=False, **options):
        result[name] = {
            "settings": dict(
                eye=eye,
                horizontal=horizontal,
                motor=motor,
                rate=rate,
                eye_plastic=eye_plastic,
                **options,
            ),
            "turns": turns,
        }

    add("initial", 0.36, 0.14, 0.025, 0.006, eye_plastic=True)
    add("all", 0.48, 0.18, 0.05, 0.006, eye_plastic=True)
    add("short", 0.48, 0.18, 0.05, 0.006, 3, True)
    add("compact", 0.43, 0.154, 0.05, 0.007)
    add("fast", 0.46, 0.145, 0.05, 0.01)
    add("slow", 0.4, 0.14, 0.06, 0.009)
    add("low", 0.42, 0.1, 0.06, 0.013)
    add("sparse", 0.39, 0.13, 0.045, 0.013)
    add("extended", 0.43, 0.155, 0.04, 0.006, 10)
    add("sensitive", 0.425, 0.18, 0.04, 0.009)
    add("delayed", 0.44, 0.145, 0.045, 0.013, interval=3600)
    add("fixed_inner", 0.43, 0.15, 0.05, 0.01, inner_plastic=False)
    return result


def series(description, seeds, cases, revision):
    parser = ArgumentParser(description=description)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--folder", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    if bool(args.binary) != bool(args.folder):
        parser.error("supply both binary and cache directory")
    if args.binary:
        cost = collect(args.binary, args.folder, seeds, cases, args.jobs, revision=revision)
        print(json.dumps(cost), flush=True)
        write(args.archive, assemble(args.folder, seeds, cases, revision=revision))
    data = read(args.archive)
    verify(data, seeds, cases, revision=revision)
    for row in overview(data):
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    series(__doc__, SEEDS, variants(), NETWORK)
