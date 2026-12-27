"""Measure the joint effects of image duration, auditory pulses and local contact cap."""
from itertools import product
from pathlib import Path
import argparse
import subprocess

from audit import audit, require
from placement import HERE, MODEL, measure

GRID = tuple(product((24, 48), (6, 9), (4, 8)))


def trial(root, series, key, run):
    name = "-".join(map(str, key))
    directory = root / series / name
    if series == "development" and key == GRID[0]:
        directory = HERE / "placement/development/both"
    elif run:
        measure(directory, ["both", series, *map(str, key)])
    print(series, name, flush=True)
    seeds = range(15001, 15011) if series == "development" else range(15021, 15041)
    return audit(directory, seeds, limit=key[-1])["output", "paired"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "exposure")
    args = parser.parse_args()
    directory = args.run or args.report
    if args.run:
        args.run.mkdir(parents=True, exist_ok=False)
        subprocess.run(["cargo", "build", "--release", "--example", "token_binding", "--locked"],
                       cwd=MODEL, check=True)
    results = {k: trial(directory, "development", k, args.run) for k in GRID}
    def rank(key):
        image_ms, pulses, cap = key
        hits, silent = results[key]
        return (-hits, silent, image_ms + {6: 35, 9: 50}[pulses], cap)
    best = min(results, key=rank)
    print("development", results, "chosen", best, flush=True)
    final = {k: trial(directory, "exposure", k, args.run) for k in dict.fromkeys((GRID[0], best))}
    require(set(p.name for p in (directory / "exposure").iterdir()) ==
            {"-".join(map(str, k)) for k in final}, "additional confirmation layouts")
    print("confirmation", final, "gain /480", final[best][0] - final[GRID[0]][0])


if __name__ == "__main__":
    main()
