"""Public behavior tables, optional exact native replay and independent private RGB audit."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture, metrics, replay


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--pilot", type=Path)
    parser.add_argument("--mirror", type=Path)
    args = parser.parse_args()
    require(bool(args.private) == bool(args.pilot) == bool(args.mirror), "use all three physical paths together")
    require(not args.private or args.binary, "pin the native binary for the complete laboratory audit")
    root = capture.RESULTS
    results, optical = root / "summary.json", root / "pixels.json.gz"
    bundle = runner.load(capture.ARCHIVE)
    sessions = bundle["sessions"]
    if args.command == "record":
        require(not results.exists() and not optical.exists() and args.private, "fresh full verification required")
    if args.binary:
        binary = args.binary.resolve(strict=True)
    if args.private:
        expected = {k: v for k, v in bundle.items() if k != "sessions"}
        media = {"pilot": args.pilot, "mirror": args.mirror}
        require(runner.load(args.private / "sources.json") == expected == capture.metadata(media, binary),
                "different laboratory inputs")
    with ThreadPoolExecutor(max_workers=2) as pool:
        if args.binary:
            jobs = [pool.submit(replay.native, s, binary) for s in sessions]
        if args.private:
            pixels = [replay.pixels(s, args.private) for s in sessions]
            print("physical journals and native transduction verified", flush=True)
        else:
            pixels = runner.load(optical)
        if args.binary:
            for job in jobs:
                job.result()
            print("native proposals, practice and feedback exactly replayed", flush=True)
    tables, summary = metrics.evaluate(bundle, pixels)
    if args.command == "record":
        runner.save(optical, pixels)
        runner.save(results, summary)
        for filename, rows in tables.items():
            write(root / filename, rows)
    require(runner.load(optical) == pixels and runner.load(results) == summary, "changed measurements or scores")
    with TemporaryDirectory() as work:
        for filename, rows in tables.items():
            output = Path(work) / filename
            write(output, rows)
            require(output.read_bytes() == (root / filename).read_bytes(), "changed table")
    print(summary)


if __name__ == "__main__":
    main()
