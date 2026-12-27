"""Reproduce the two anatomical factors and confirm one layout on fresh graphs."""
from pathlib import Path
import argparse
import os
import subprocess
import time

from audit import audit, require

HERE = Path(__file__).resolve().parent
MODEL = HERE.parent.parent / "Modell"
LAYOUTS = ("base", "coverage", "strong", "both")


def measure(directory, parameters):
    directory.mkdir(parents=True, exist_ok=False)
    with (directory / "results.tsv").open("x") as output, (directory / "edges.tsv").open("x") as graph:
        start = time.monotonic()
        cmd = [MODEL / "target/release/examples/token_binding", *parameters]
        with subprocess.Popen(cmd, stdout=output, stderr=graph) as child:
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
            if child.returncode:
                raise subprocess.CalledProcessError(child.returncode, cmd)
        elapsed = time.monotonic() - start
        print("elapsed_s", elapsed, "peak_KiB", usage.ru_maxrss)
        return elapsed, usage.ru_maxrss


def trial(directory, series, layout, run):
    if (series, layout) == ("development", "base"):
        directory = HERE
    else:
        directory = directory / series / layout
        if run:
            measure(directory, [layout,series])
    print(series, layout, flush=True)
    first = 15001 if series == "development" else 15011
    return audit(directory, range(first, first + 10))["output", "paired"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="empty path for new results")
    parser.add_argument("--report", type=Path, default=HERE / "placement")
    args = parser.parse_args()
    directory = args.run or args.report
    if args.run:
        args.run.mkdir(parents=True, exist_ok=False)
        subprocess.run(["cargo", "build", "--release", "--example", "token_binding", "--locked"],
                       cwd=MODEL, check=True)
    selection = {k: trial(directory, "development", k, args.run) for k in LAYOUTS}
    best = max(selection, key=lambda k: (selection[k][0], -selection[k][1]))
    print("development", selection, "chosen", best, flush=True)
    compare = {k: trial(directory, "confirmation", k, args.run) for k in dict.fromkeys(("base", best))}
    require(set(p.name for p in (directory / "confirmation").iterdir()) == set(compare),
            "additional confirmation layouts")
    print("confirmation", compare, "gain /240", compare[best][0] - compare["base"][0])


if __name__ == "__main__":
    main()
