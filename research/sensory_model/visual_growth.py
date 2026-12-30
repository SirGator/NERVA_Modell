"""Replay live changes in the recurrent graph of isolated VGA guests."""

import hashlib
import json
import os
import subprocess
import sys
import time
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_organization.trials import read, write

from . import visual_guest as guest
from .audit_visual_growth import evaluate
from .cohort import compact, records

REVISION = "39adb4ab10acb045b671d56317f5d06d288ad664"
SEEDS = range(32000, 32024)
ARCHIVE = Path(__file__).parent / "results" / "visual-growth.jsonl.xz"
OPTIONS = ["smoke", "--core-graph", "--record-frames", "--steps", "40"]
LAYOUTS = {
    "native": [],
    **{f"h{n}": ["--hemispheres", str(n)] for n in (1, 2, 3, 4, 6, 8, 16)},
    "h4_layers": ["--hemispheres", "4", "--layers", "4"],
    "h4_clusters": ["--hemispheres", "4", "--clusters", "4"],
    "fixed_native": ["--fixed-topology"],
    "fixed_h4_clusters": ["--hemispheres", "4", "--clusters", "4", "--fixed-topology"],
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def observation(directory):
    def get(file):
        return json.loads((directory / file).read_bytes())

    report = get("report.json")
    del report["output"]
    trace = guest.lines(directory, "trace.csv")
    events = guest.lines(directory, "structure.csv")
    screens = [sha(directory / "frames" / f"{i:06}.ppm") for i in range(41)]
    if (
        screens[0] != sha(directory / "first.ppm")
        or screens[-1] != sha(directory / "last.ppm")
        or screens[-1] != sha(directory / "current.ppm")
    ):
        raise ValueError("unmatched guest images")
    return {
        "report": report,
        "initial": get("core-initial.json"),
        "final": get("core-final.json"),
        "events": events,
        "trace": trace,
        "screens": screens,
    }


def play(binary, options):
    with TemporaryDirectory(prefix="nerva-growth-") as root:
        directory = Path(root) / "session"
        started = time.monotonic_ns()
        process = subprocess.run(
            [guest.RESEARCH.parent / "Modell/run-demo.sh", *options, "--output", directory],
            capture_output=True,
            text=True,
            check=False,
            env=os.environ | {"NERVA_VM_BINARY": str(binary.resolve())},
        )
        elapsed = time.monotonic_ns() - started
        if process.returncode or "VISUAL_CONTROL_PASS" not in process.stdout:
            raise RuntimeError(f"VGA run failed for {options}: {process.stderr[-500:]}")
        # Keep the observations and image hashes. Only the scratch directory contains PPMs.
        return observation(directory), elapsed


def collect(binary, folder, jobs):
    if not binary.is_file():
        raise ValueError("Build the regular VM first.")
    folder.mkdir(exist_ok=True, parents=True)
    engine = sha(binary)

    def one(task):
        seed, name = task
        options = OPTIONS + ["--seed", str(seed)] + LAYOUTS[name]
        description = {
            "seed": seed,
            "name": name,
            "options": options,
            "engine": engine,
            "revision": REVISION,
        }
        path = folder / f"{name}-{seed}.json.gz"
        if path.exists():
            if read(path)["description"] != description:
                raise ValueError("cache entry belongs to a different experiment")
            return False
        records, elapsed = play(binary, options)
        if sha(binary) != engine:
            raise ValueError("changed executable during guest experiment")
        write(path, {"description": description, "records": records, "elapsed_ns": elapsed})
        return True

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        count = 0
        for n, completed in enumerate(pool.map(one, product(SEEDS, LAYOUTS)), 1):
            count += completed
            if n % len(LAYOUTS) == 0:
                print(
                    f"{n} of {len(SEEDS) * len(LAYOUTS)} completed including {count} new sessions",
                    flush=True,
                    file=sys.stderr,
                )


def publish(folder, archive):
    """Make an archive visible only after all 288 sessions pass the replay."""
    if archive.exists():
        compact(folder, archive, SEEDS, LAYOUTS)
        return evaluate(records(archive))
    archive.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="guest-growth-", dir=archive.parent) as tmp:
        candidate = Path(tmp) / archive.name
        compact(folder, candidate, SEEDS, LAYOUTS)
        result = evaluate(records(candidate))
        archive.hardlink_to(candidate)
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument(
        "--simulate", type=Path, help="Directory for newly collected or cached observations"
    )
    parser.add_argument("--binary", type=Path, default=guest.PROGRAM)
    parser.add_argument("--jobs", type=int, choices=range(1, 7), default=1)
    args = parser.parse_args()
    if args.simulate:
        collect(args.binary, args.simulate, args.jobs)
        result = publish(args.simulate, args.archive)
    else:
        result = evaluate(records(args.archive))

    print(json.dumps(result, sort_keys=True, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
