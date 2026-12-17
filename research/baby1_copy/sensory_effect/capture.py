"""Supply only original RGB bytes to a passive receptor probe."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
HISTORY = LAB / "baby1_action_copy/results/observations.json.gz"
PAIRED = HERE.parent / "paired_debian/observations.json"
TRANSFER = HERE.parent / "transfer_results/observations.json.gz"
BINARY = LAB / "target/release/examples/baby1_sensor"


def trajectory(r, paired):
    if paired:
        return "-".join((r["tile"], r["pointer"], r["action"])), [r["before"], r["after"]]
    require(len(r["rows"]) == 48, "wrong historical length")
    timeline = [r["initial"]]
    for row in r["rows"]:
        require(timeline[-1] == row["before"], "broken trajectory")
        timeline.append(row["after"])
    return desktop.name(r["seed"], r["context"], r["arm"]), timeline


def design(paired):
    return [trajectory(r, paired) for r in runner.load(PAIRED if paired else HISTORY)["records"]]


def inputs():
    return {f.name: fingerprint(f) for f in (HISTORY, PAIRED, HERE / "PLAN.md")}


def capture(source, timeline, bands):
    observed = []
    with TemporaryDirectory() as work:
        rgb = Path(work) / "screen.rgb"
        with model.connected(Path(work), ["--diagnose-bands"] if bands else []) as host:
            for image in timeline:
                rgb.write_bytes(desktop.read_rgb(source, image))
                observed.append(model.exchange(host.proc, str(rgb)))
    return observed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", required=True, type=Path)
    parser.add_argument("--paired", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "results")
    parser.add_argument("--workers", type=int, default=3, choices=range(1, 5))
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    model.BIN = BINARY.resolve(strict=True)
    meta = {"inputs": inputs(), "binary": fingerprint(BINARY), "transfer": fingerprint(TRANSFER)}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for paired, root, phase in [(False, args.history, "history"), (True, args.paired, "paired")]:
            jobs = {}
            for name, sequence in design(paired):
                key = runner.digest(sequence)
                if key not in jobs:
                    jobs[key] = pool.submit(capture, root / name / "frames", sequence, paired)
            meta[phase] = {key: job.result() for key, job in jobs.items()}
            print(phase, len(jobs), "unique physical RGB histories", flush=True)
    require(fingerprint(BINARY) == meta["binary"], "changed sensor")
    runner.save(args.output / "observations.json.gz", meta)


if __name__ == "__main__":
    main()
