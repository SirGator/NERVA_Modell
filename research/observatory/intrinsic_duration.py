"""Audit continuation of the archived pilot. The follow-up panel repeats images."""

import argparse
from pathlib import Path

from . import journal
from .intrinsic_evidence import (
    ARCHIVE,
    capture,
    check,
    fingerprint,
    read,
    report,
    verify_probe,
    verify_stage,
)
from .intrinsic_line import ARMS, START, STEPS, sealed_input

RESULTS = Path(__file__).with_name("intrinsic-duration.json.gz")


def collect(root, path, last_segment=None):
    root, path = root.resolve(), path.resolve()
    observer = root / "bin/observe"
    folder = root / "guarded/segment-0002"
    source = journal.validated(folder)
    journal.native_input(folder, source, observer=observer)
    samples = []
    for i in range(3, 8 if last_segment else 5):
        folder, child = sealed_input(
            root, i, folder, source, last_segment.resolve() if last_segment else None
        )
        measurement = capture(path, child["native"]["offset"], info=i in (4, 7))
        measurement["recording"] = {
            "journal": child["journal_sha256"],
            "framework": child["framework_revision"],
            "expected": child["native"]["sha256"],
            "source": source["native"]["sha256"],
            "elapsed": child["completed"] - child["created"],
            "paired_fork": i == 7,
        }
        samples.append(measurement)
        source = child
    return samples


def verify(samples):
    pilot = read(ARCHIVE)["pilot"]
    parent = pilot["summary"]
    check(len(samples) in (2, 5), "need either 30 or 60 minutes")
    for i, stage in enumerate(samples, 3):
        data = stage["summary"]
        ref = stage["recording"]
        check(
            ref["elapsed"] > 0
            and ref["paired_fork"] == (i == 7)
            and ref["framework"] == parent["recorded_framework"]
            and data["offset"] == START + STEPS * (i - 1),
            "different origin or time",
        )
        if i <= 4:
            check(
                ref["journal"] == pilot["panel"]["journals"][i - 1], "different calibration history"
            )
        verify_stage(data, None, ref, ARMS, previous=parent)
        if i in (4, 7):
            check(
                stage["probe"].get("repeat_panel") is True
                and fingerprint(stage["panel"]) == fingerprint(pilot["panel"]),
                "different repeat panel",
            )
            verify_probe(stage, ARMS, 33024, pilot["panel"]["images"])
        parent = data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, metavar=("ROOT", "PILOT"), type=Path)
    parser.add_argument("--archive", default=RESULTS, type=Path)
    parser.add_argument("--last-segment", type=Path)
    args = parser.parse_args()
    if args.collect:
        if any(
            args.archive.resolve().is_relative_to(p.resolve())
            for p in (*args.collect, args.last_segment)
            if p is not None
        ):
            parser.error("keep evidence separate from recorded data")
        data = collect(*args.collect, args.last_segment)
    else:
        if args.last_segment:
            parser.error("a paired input segment is only needed with --collect")
        data = read(args.archive)
    verify(data)
    if args.collect:
        journal.store(args.archive, data)
    for i, stage in enumerate(data, 2):
        s = stage["summary"]
        print(10 * i, "min, CPU replay wall s", round(s["wall_seconds"], 2))
        if "probe" in stage:
            report(stage)


if __name__ == "__main__":
    main()
